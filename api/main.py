"""Dịch vụ REST FastAPI cho ExplainTree (mục 4.4 AGENTS.md, R2, R6)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from api.schemas import BuildTreeRequest, CounterfactualRequest, PredictRequest
from explaintree.data import (
    DataFormatError,
    Dataset,
    apply_imputer,
    fit_imputer,
    load_csv,
    train_test_split,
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


@dataclass
class _StoredTree:
    tree: Node
    val_dataset: Dataset
    test_dataset: Dataset
    imputation_info: dict[str, str]


_DATASETS: dict[str, _StoredDataset] = {}
_TREES: dict[str, _StoredTree] = {}

app = FastAPI(title="ExplainTree API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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


@app.post("/datasets")
async def upload_dataset(file: UploadFile = _UPLOAD_FILE) -> dict[str, object]:
    """Tải tệp CSV, suy luận kiểu cột và đếm ô trống."""
    content = await file.read()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Tệp CSV không đúng mã hóa UTF-8.") from exc

    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise HTTPException(status_code=400, detail="Tệp CSV cần ít nhất 1 dòng tiêu đề và 1 dòng dữ liệu.")
    header = [c.strip() for c in lines[0].split(",")]
    if not header or any(not c for c in header):
        raise HTTPException(status_code=400, detail="Dòng tiêu đề CSV không hợp lệ hoặc có cột rỗng.")

    try:
        # Dùng cột cuối tạm thời để tận dụng hàm kiểm tra kiểu cột và ô trống của lõi.
        temp_ds = load_csv(text, target_column=header[-1], from_text=True)
    except DataFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    dataset_id = str(uuid.uuid4())[:8]
    col_types: dict[str, str] = {**temp_ds.feature_types, temp_ds.target: "categorical"}
    miss_counts: dict[str, int] = {**temp_ds.missing_counts, temp_ds.target: 0}
    _DATASETS[dataset_id] = _StoredDataset(
        raw_text=text,
        columns=header,
        column_types=col_types,
        missing_counts=miss_counts,
        row_count=len(temp_ds),
    )
    return {
        "dataset_id": dataset_id,
        "columns": header,
        "column_types": col_types,
        "missing_counts": miss_counts,
        "row_count": len(temp_ds),
    }


@app.post("/trees")
def create_tree(req: BuildTreeRequest) -> dict[str, object]:
    """Dựng cây ID3 hoặc C4.5 từ dataset đã tải lên."""
    stored = _DATASETS.get(req.dataset_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy dataset_id '{req.dataset_id}'.")

    try:
        full_ds = load_csv(stored.raw_text, target_column=req.target_column, from_text=True)
        train_raw, test_raw = train_test_split(full_ds, test_ratio=req.test_ratio, seed=req.seed)
        plan = fit_imputer(train_raw)
        train_clean = apply_imputer(train_raw, plan)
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
    _TREES[tree_id] = _StoredTree(
        tree=tree,
        val_dataset=test_clean,
        test_dataset=test_clean,
        imputation_info=train_clean.imputation_info,
    )
    return {
        "tree_id": tree_id,
        "criterion": req.criterion,
        "nodes": tree.count_nodes(),
        "leaves": tree.count_leaves(),
        "depth": tree.depth(),
        "train_accuracy": _accuracy(tree, train_clean),
        "test_accuracy": _accuracy(tree, test_clean),
        "imputation_info": train_clean.imputation_info,
        "tree": tree.to_dict(),
    }


@app.post("/trees/{tree_id}/prune")
def prune_tree(tree_id: str) -> dict[str, object]:
    """Cắt tỉa giảm lỗi và trả về so sánh trước/sau."""
    stored = _TREES.get(tree_id)
    if stored is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tree_id '{tree_id}'.")

    res = reduced_error_prune(stored.tree, stored.val_dataset)
    stored.tree = res.tree
    return {
        "tree_id": tree_id,
        "nodes_before": res.nodes_before,
        "nodes_after": res.nodes_after,
        "leaves_before": res.leaves_before,
        "leaves_after": res.leaves_after,
        "accuracy_before": res.val_acc_before,
        "accuracy_after": res.val_acc_after,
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
