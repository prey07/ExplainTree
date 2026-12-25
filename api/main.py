"""Dịch vụ REST FastAPI cho ExplainTree (mục 4.4 AGENTS.md, R2, R6)."""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from typing import Literal, TypeVar

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.errors import validation_error_handler
from api.schemas import (
    BuildTreeRequest,
    CounterfactualRequest,
    CrossValidateRequest,
    FairnessRequest,
    PredictRequest,
)
from explaintree.data import (
    DEFAULT_MISSING_TOKENS,
    DataFormatError,
    Dataset,
    ImputationPlan,
    apply_imputer,
    complete_row,
    drop_features,
    fit_imputer,
    load_csv,
    summarize_columns,
    train_val_test_split,
)
from explaintree.eval import group_fairness_audit, k_fold_cross_validate
from explaintree.explain import explain_prediction, extract_rules, find_counterfactual
from explaintree.prune import reduced_error_prune
from explaintree.tree import Node, build_tree, predict


@dataclass
class _StoredDataset:
    raw_text: str
    columns: list[str]
    column_types: dict[str, str]
    missing_counts: dict[str, int]
    row_count: int
    missing_tokens: tuple[str, ...] = DEFAULT_MISSING_TOKENS


@dataclass
class _StoredTree:
    tree: Node
    val_dataset: Dataset
    test_dataset: Dataset
    imputation_info: dict[str, str]
    # Giữ cả cột đã loại khỏi huấn luyện để kiểm toán công bằng.
    test_raw_rows: list[dict[str, float | str | None]]
    plan: ImputationPlan
    domains: dict[str, list[str]]
    pruned: Node | None = None


TreeVersion = Literal["full", "pruned"]


def _get_tree(tree_id: str) -> _StoredTree:
    stored = _TREES.get(tree_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tree_id '{tree_id}'.")
    return stored


def _pick_version(stored: _StoredTree, version: TreeVersion | None) -> Node:
    """Chọn cây đầy đủ hay cây đã cắt; không nói rõ thì dùng cây đã cắt nếu có."""
    if version == "full":
        return stored.tree
    if stored.pruned is not None:
        return stored.pruned
    if version == "pruned":
        raise HTTPException(status_code=400, detail="Cây này chưa được cắt tỉa.")
    return stored.tree


def _complete(
    stored: _StoredTree, row: dict[str, float | str | None]
) -> tuple[dict[str, float | str | None], dict[str, float | str | None]]:
    """Điền ô trống của hồ sơ giống lúc huấn luyện; trả 400 nếu cột số nhận chữ."""
    try:
        return complete_row(row, stored.plan, dict(stored.test_dataset.feature_types))
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # Giới hạn 10 MB mỗi tệp CSV tải lên.
MAX_STORED_ITEMS = 50
MAX_LISTED_VALUES = 200
_T = TypeVar("_T")

_DATASETS: dict[str, _StoredDataset] = {}
_TREES: dict[str, _StoredTree] = {}


def _store_with_limit(store: dict[str, _T], key: str, value: _T) -> None:
    """Lưu mục mới và xóa mục cũ nhất nếu vượt quá MAX_STORED_ITEMS."""
    while len(store) >= MAX_STORED_ITEMS:
        oldest_key = next(iter(store))
        del store[oldest_key]
    store[key] = value


def _cors_origins() -> list[str]:
    """Đọc danh sách origin CORS hợp lệ từ biến môi trường."""
    raw = os.getenv("EXPLAINTREE_CORS_ORIGINS", "http://localhost:5173")
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:5173"]


app = FastAPI(title="ExplainTree API", version="0.1.0")
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _accuracy(tree: Node, dataset: Dataset) -> float:
    if len(dataset) == 0:
        return 0.0
    preds = predict(tree, dataset.rows)
    return sum(1 for p, y in zip(preds, dataset.labels, strict=True) if p == y) / len(dataset)


@app.get("/health")
def health() -> dict[str, str]:
    """Kiểm tra dịch vụ đang hoạt động."""
    return {"status": "ok", "service": "ExplainTree API"}


_UPLOAD_FILE = File(...)
_MISSING_TOKENS_FORM = Form(default=None)


def _parse_missing_tokens(raw: str | None) -> tuple[str, ...]:
    """Chuyển chuỗi missing_tokens (phân tách bằng dấu phẩy) thành tuple."""
    if raw is None or not raw.strip():
        return DEFAULT_MISSING_TOKENS
    tokens = tuple(tok.strip() for tok in raw.split(","))
    return ("", *tokens) if "" not in tokens else tokens


@app.post("/datasets")
async def upload_dataset(
    file: UploadFile = _UPLOAD_FILE,
    missing_tokens: str | None = _MISSING_TOKENS_FORM,
) -> dict[str, object]:
    """Tải tệp CSV, suy luận kiểu cột và đếm ô trống."""
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Tệp CSV vượt quá kích thước tối đa ({MAX_UPLOAD_BYTES} bytes).",
        )
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Tệp CSV không đúng mã hóa UTF-8.") from exc

    tokens = _parse_missing_tokens(missing_tokens)
    try:
        summaries, data_rows = summarize_columns(text, tokens)
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    header = [col.name for col in summaries]
    col_types: dict[str, str] = {col.name: col.column_type for col in summaries}
    miss_counts = {col.name: col.missing_count for col in summaries}
    dataset_id = str(uuid.uuid4())[:8]
    _store_with_limit(
        _DATASETS,
        dataset_id,
        _StoredDataset(
            raw_text=text,
            columns=header,
            column_types=col_types,
            missing_counts=miss_counts,
            row_count=len(data_rows),
            missing_tokens=tokens,
        ),
    )
    preview_rows = [
        {
            name: ("" if cell.strip() in tokens else cell.strip())
            for name, cell in zip(header, row, strict=True)
        }
        for row in data_rows[:8]
    ]
    return {
        "dataset_id": dataset_id,
        "columns": header,
        "column_types": col_types,
        "missing_counts": miss_counts,
        "row_count": len(data_rows),
        "missing_tokens": list(tokens),
        "preview_rows": preview_rows,
        "distinct_values": {
            col.name: col.distinct_values
            for col in summaries
            # Cột quá nhiều giá trị thì giao diện dùng ô nhập chữ thay cho danh sách chọn.
            # Cột số cũng cần danh sách này, phòng khi người dùng đổi nó sang rời rạc.
            if len(col.distinct_values) <= MAX_LISTED_VALUES
        },
    }


@app.post("/trees")
def create_tree(req: BuildTreeRequest) -> JSONResponse:
    """Dựng cây ID3 hoặc C4.5 từ dataset đã tải lên (chia 3 tập train/val/test)."""
    stored = _DATASETS.get(req.dataset_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy dataset_id '{req.dataset_id}'.")

    try:
        full_ds = load_csv(
            stored.raw_text,
            target_column=req.target_column,
            from_text=True,
            missing_tokens=stored.missing_tokens,
            column_types=req.column_types,
        )
        train_raw, val_raw, test_raw = train_val_test_split(
            full_ds, val_ratio=req.val_ratio, test_ratio=req.test_ratio, seed=req.seed
        )
        excluded = req.excluded_features
        train_kept = drop_features(train_raw, excluded)
        plan = fit_imputer(train_kept)
        train_clean = apply_imputer(train_kept, plan)
        val_clean = apply_imputer(drop_features(val_raw, excluded), plan)
        test_clean = apply_imputer(drop_features(test_raw, excluded), plan)
        tree = build_tree(
            train_clean,
            criterion=req.criterion,
            max_depth=req.max_depth,
            min_samples_leaf=req.min_samples_leaf,
        )
        # Tự ghi JSON vì bộ ghi mặc định của FastAPI bản mới giới hạn độ lồng của cây sâu.
        response = _tree_response(tree, req, (train_clean, val_clean, test_clean), full_ds)
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RecursionError as exc:
        raise HTTPException(
            status_code=400, detail="Cây quá sâu. Hãy đặt độ sâu tối đa (ví dụ 20) rồi thử lại."
        ) from exc

    tree_id = str(uuid.uuid4())[:8]
    _store_with_limit(
        _TREES,
        tree_id,
        _StoredTree(
            tree=tree,
            val_dataset=val_clean,
            test_dataset=test_clean,
            imputation_info=train_clean.imputation_info,
            test_raw_rows=test_raw.rows,
            plan=plan,
            domains=_domains(full_ds),
        ),
    )
    return JSONResponse({"tree_id": tree_id, **response})


def _domains(dataset: Dataset) -> dict[str, list[str]]:
    """Các giá trị có thật của từng cột rời rạc, để phản thực tế không đề xuất giá trị lạ."""
    return {
        feat: sorted({str(row[feat]) for row in dataset.rows if row[feat] is not None})
        for feat in dataset.features
        if dataset.feature_types[feat] == "categorical"
    }


def _tree_response(
    tree: Node, req: BuildTreeRequest, parts: tuple[Dataset, Dataset, Dataset], full_ds: Dataset
) -> dict[str, object]:
    """Gom số liệu của cây vừa dựng."""
    train, val, test = parts
    return {
        "criterion": req.criterion,
        "nodes": tree.count_nodes(),
        "leaves": tree.count_leaves(),
        "depth": tree.depth(),
        "train_accuracy": _accuracy(tree, train),
        "val_accuracy": _accuracy(tree, val),
        "test_accuracy": _accuracy(tree, test),
        "imputation_info": train.imputation_info,
        "features": train.features,
        "labels": sorted(set(full_ds.labels)),
        "tree": tree.to_dict(),
    }


@app.post("/trees/{tree_id}/prune")
def prune_tree(tree_id: str) -> JSONResponse:
    """Cắt tỉa giảm lỗi chỉ trên tập kiểm định và báo cáo độ chính xác cả val lẫn test.

    Luôn cắt từ cây đầy đủ nên gọi nhiều lần vẫn cho cùng một so sánh trước và sau.
    """
    stored = _get_tree(tree_id)

    test_acc_before = _accuracy(stored.tree, stored.test_dataset)
    res = reduced_error_prune(stored.tree, stored.val_dataset)
    test_acc_after = _accuracy(res.tree, stored.test_dataset)
    stored.pruned = res.tree
    return JSONResponse({
        "tree_id": tree_id,
        "depth_after": res.tree.depth(),
        "nodes_before": res.nodes_before,
        "nodes_after": res.nodes_after,
        "leaves_before": res.leaves_before,
        "leaves_after": res.leaves_after,
        "val_accuracy_before": res.val_acc_before,
        "val_accuracy_after": res.val_acc_after,
        "test_accuracy_before": test_acc_before,
        "test_accuracy_after": test_acc_after,
        "pruned_count": res.pruned_count,
        "tree": res.tree.to_dict(),
    })


@app.post("/trees/{tree_id}/predict")
def predict_row(
    tree_id: str, req: PredictRequest, version: TreeVersion | None = None
) -> dict[str, object]:
    """Dự đoán một hồ sơ kèm đường đi quyết định và quy tắc NẾU-THÌ."""
    stored = _get_tree(tree_id)

    row, filled = _complete(stored, req.row)
    expl = explain_prediction(_pick_version(stored, version), row)
    return {
        "label": expl.label,
        "path": [
            {"feature": c.feature, "operator": c.operator, "value": c.value} for c in expl.path
        ],
        "rule_text": expl.rule_text,
        "fallback_used": expl.fallback_used,
        "filled_values": filled,
    }


@app.get("/trees/{tree_id}/rules")
def get_rules(tree_id: str, version: TreeVersion | None = None) -> dict[str, object]:
    """Xuất toàn bộ cây thành tập quy tắc NẾU-THÌ."""
    stored = _get_tree(tree_id)

    rules = extract_rules(_pick_version(stored, version))
    return {
        "tree_id": tree_id,
        "count": len(rules),
        "rules": [
            {
                "label": r.label,
                "rule_text": r.to_vietnamese(),
                "class_counts": r.class_counts,
                "is_default": r.is_default,
            }
            for r in rules
        ],
    }


@app.post("/trees/{tree_id}/counterfactual")
def get_counterfactual(
    tree_id: str, req: CounterfactualRequest, version: TreeVersion | None = None
) -> dict[str, object]:
    """Tìm phản thực tế tối tiểu cho một hồ sơ."""
    stored = _get_tree(tree_id)

    row, filled = _complete(stored, req.row)
    cf = find_counterfactual(
        _pick_version(stored, version), row, target_label=req.target_label, domains=stored.domains
    )
    if cf is None:
        return {
            "found": False,
            "message": "Không có cách đổi nào đạt được kết quả mong muốn trên cây này.",
            "filled_values": filled,
        }
    return {
        "found": True,
        "original_label": cf.original_label,
        "target_label": cf.target_label,
        "num_changes": cf.num_changes,
        "changes": [
            {
                "feature": c.feature,
                "old_value": c.old_value,
                "operator": c.operator,
                "new_value": c.new_value,
                "lower_bound": c.lower_bound,
                "upper_bound": c.upper_bound,
            }
            for c in cf.changes
        ],
        "message": cf.to_vietnamese(),
        "filled_values": filled,
    }


@app.post("/datasets/{dataset_id}/cross-validate")
def cross_validate_dataset(dataset_id: str, req: CrossValidateRequest) -> dict[str, object]:
    """Chạy kiểm chứng chéo k lần (mặc định 10 lần) bằng hàm của lõi eval/."""
    stored = _DATASETS.get(dataset_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy dataset_id '{dataset_id}'.")

    try:
        full_ds = load_csv(
            stored.raw_text,
            target_column=req.target_column,
            from_text=True,
            missing_tokens=stored.missing_tokens,
            column_types=req.column_types,
        )
        cv = k_fold_cross_validate(
            drop_features(full_ds, req.excluded_features),
            k=req.k,
            criterion=req.criterion,
            max_depth=req.max_depth,
            min_samples_leaf=req.min_samples_leaf,
            seed=req.seed,
        )
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "dataset_id": dataset_id,
        "k": cv.k,
        "criterion": cv.criterion,
        "mean_accuracy": cv.mean_accuracy,
        "mean_f1_macro": cv.mean_f1_macro,
        "mean_f1_weighted": cv.mean_f1_weighted,
        "accuracies": cv.accuracies,
        "f1_macros": cv.f1_macros,
        "f1_weighteds": cv.f1_weighteds,
    }


@app.post("/trees/{tree_id}/fairness")
def check_fairness(
    tree_id: str, req: FairnessRequest, version: TreeVersion | None = None
) -> dict[str, object]:
    """Kiểm tra công bằng theo nhóm trên tập kiểm tra bằng hàm của lõi eval/."""
    stored = _get_tree(tree_id)

    if req.sensitive_feature not in stored.test_raw_rows[0]:
        raise HTTPException(
            status_code=400,
            detail=f"Không tìm thấy cột nhạy cảm '{req.sensitive_feature}' trong tập dữ liệu.",
        )

    preds = predict(_pick_version(stored, version), stored.test_dataset.rows)
    raw_vals = [row[req.sensitive_feature] for row in stored.test_raw_rows]
    sens_vals = ["(thiếu)" if val is None else str(val) for val in raw_vals]
    report = group_fairness_audit(
        preds,
        sens_vals,
        sensitive_feature=req.sensitive_feature,
        positive_label=req.positive_label,
        min_group_size=req.min_group_size,
    )
    return {
        "tree_id": tree_id,
        "sensitive_feature": report.sensitive_feature,
        "used_in_training": report.sensitive_feature in stored.test_dataset.features,
        "positive_label": report.positive_label,
        "min_group_size": report.min_group_size,
        "group_counts": report.group_counts,
        "positive_rates": report.positive_rates,
        "wilson_ci": {g: list(ci) for g, ci in report.wilson_ci.items()},
        "sufficient_sample": report.sufficient_sample,
        "demographic_parity_diff": report.demographic_parity_diff,
    }

