"""Dịch vụ REST FastAPI cho ExplainTree (mục 4.4 AGENTS.md, R2, R6)."""

from __future__ import annotations

import csv
import io
import os
import uuid
from dataclasses import dataclass
from typing import TypeVar

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from api.schemas import BuildTreeRequest, CounterfactualRequest, PredictRequest
from explaintree.data import (
    DEFAULT_MISSING_TOKENS,
    DataFormatError,
    Dataset,
    apply_imputer,
    fit_imputer,
    load_csv,
    train_val_test_split,
)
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


MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # Giới hạn 10 MB mỗi tệp CSV tải lên.
MAX_STORED_ITEMS = 50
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

    parsed_rows = [row for row in csv.reader(io.StringIO(text)) if any(c.strip() for c in row)]
    if len(parsed_rows) < 2:
        raise HTTPException(status_code=400, detail="Tệp CSV cần ít nhất 1 dòng tiêu đề và 1 dòng dữ liệu.")
    header = [c.strip() for c in parsed_rows[0]]
    if not header or any(not c for c in header):
        raise HTTPException(status_code=400, detail="Dòng tiêu đề CSV không hợp lệ hoặc có cột rỗng.")

    tokens = _parse_missing_tokens(missing_tokens)
    try:
        # Dùng cột cuối tạm thời để tận dụng hàm kiểm tra kiểu cột và ô trống của lõi.
        temp_ds = load_csv(
            text, target_column=header[-1], from_text=True, missing_tokens=tokens
        )
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    dataset_id = str(uuid.uuid4())[:8]
    col_types: dict[str, str] = {**temp_ds.feature_types, temp_ds.target: "categorical"}
    miss_counts: dict[str, int] = {**temp_ds.missing_counts, temp_ds.target: 0}
    _store_with_limit(
        _DATASETS,
        dataset_id,
        _StoredDataset(
            raw_text=text,
            columns=header,
            column_types=col_types,
            missing_counts=miss_counts,
            row_count=len(temp_ds),
            missing_tokens=tokens,
        ),
    )
    return {
        "dataset_id": dataset_id,
        "columns": header,
        "column_types": col_types,
        "missing_counts": miss_counts,
        "row_count": len(temp_ds),
        "missing_tokens": list(tokens),
    }


@app.post("/trees")
def create_tree(req: BuildTreeRequest) -> dict[str, object]:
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
        )
        train_raw, val_raw, test_raw = train_val_test_split(
            full_ds, val_ratio=req.val_ratio, test_ratio=req.test_ratio, seed=req.seed
        )
        plan = fit_imputer(train_raw)
        train_clean = apply_imputer(train_raw, plan)
        val_clean = apply_imputer(val_raw, plan)
        test_clean = apply_imputer(test_raw, plan)
        tree = build_tree(
            train_clean,
            criterion=req.criterion,
            max_depth=req.max_depth,
            min_samples_leaf=req.min_samples_leaf,
        )
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    tree_id = str(uuid.uuid4())[:8]
    _store_with_limit(
        _TREES,
        tree_id,
        _StoredTree(
            tree=tree,
            val_dataset=val_clean,
            test_dataset=test_clean,
            imputation_info=train_clean.imputation_info,
        ),
    )
    return {
        "tree_id": tree_id,
        "criterion": req.criterion,
        "nodes": tree.count_nodes(),
        "leaves": tree.count_leaves(),
        "depth": tree.depth(),
        "train_accuracy": _accuracy(tree, train_clean),
        "val_accuracy": _accuracy(tree, val_clean),
        "test_accuracy": _accuracy(tree, test_clean),
        "imputation_info": train_clean.imputation_info,
        "tree": tree.to_dict(),
    }


@app.post("/trees/{tree_id}/prune")
def prune_tree(tree_id: str) -> dict[str, object]:
    """Cắt tỉa giảm lỗi chỉ trên tập kiểm định và báo cáo độ chính xác cả val lẫn test."""
    stored = _TREES.get(tree_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tree_id '{tree_id}'.")

    test_acc_before = _accuracy(stored.tree, stored.test_dataset)
    res = reduced_error_prune(stored.tree, stored.val_dataset)
    test_acc_after = _accuracy(res.tree, stored.test_dataset)
    stored.tree = res.tree
    return {
        "tree_id": tree_id,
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
    }


@app.post("/trees/{tree_id}/predict")
def predict_row(tree_id: str, req: PredictRequest) -> dict[str, object]:
    """Dự đoán một hồ sơ kèm đường đi quyết định và quy tắc NẾU-THÌ."""
    stored = _TREES.get(tree_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tree_id '{tree_id}'.")

    expl = explain_prediction(stored.tree, req.row)
    return {
        "label": expl.label,
        "path": [
            {"feature": c.feature, "operator": c.operator, "value": c.value} for c in expl.path
        ],
        "rule_text": expl.rule_text,
        "fallback_used": expl.fallback_used,
    }


@app.get("/trees/{tree_id}/rules")
def get_rules(tree_id: str) -> dict[str, object]:
    """Xuất toàn bộ cây thành tập quy tắc NẾU-THÌ."""
    stored = _TREES.get(tree_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tree_id '{tree_id}'.")

    rules = extract_rules(stored.tree)
    return {
        "tree_id": tree_id,
        "count": len(rules),
        "rules": [
            {
                "label": r.label,
                "rule_text": r.to_vietnamese(),
                "class_counts": r.class_counts,
            }
            for r in rules
        ],
    }


@app.post("/trees/{tree_id}/counterfactual")
def get_counterfactual(tree_id: str, req: CounterfactualRequest) -> dict[str, object]:
    """Tìm phản thực tế tối tiểu cho một hồ sơ."""
    stored = _TREES.get(tree_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tree_id '{tree_id}'.")

    cf = find_counterfactual(stored.tree, req.row, target_label=req.target_label)
    if cf is None:
        return {
            "found": False,
            "message": "Không tìm thấy lá nào mang nhãn mục tiêu khác để đổi kết quả.",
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
    }
