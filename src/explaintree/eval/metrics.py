"""Các chỉ số đánh giá và kiểm chứng chéo k-fold (N1)."""

from __future__ import annotations

import random
from dataclasses import dataclass

from explaintree.data.imputer import apply_imputer, fit_imputer
from explaintree.data.loader import DataFormatError, Dataset
from explaintree.tree.builder import Criterion, build_tree, predict


@dataclass(frozen=True)
class EvaluationMetrics:
    """Kết quả đánh giá accuracy và F1 (macro & weighted)."""

    accuracy: float
    f1_macro: float
    f1_weighted: float


@dataclass(frozen=True)
class CrossValidationResult:
    """Kết quả kiểm chứng chéo k-fold."""

    k: int
    criterion: Criterion
    accuracies: list[float]
    f1_macros: list[float]
    f1_weighteds: list[float]
    mean_accuracy: float
    mean_f1_macro: float
    mean_f1_weighted: float


def compute_metrics(y_true: list[str], y_pred: list[str]) -> EvaluationMetrics:
    """Tính accuracy, F1-macro và F1-weighted từ nhãn thật và nhãn dự đoán."""
    if len(y_true) != len(y_pred):
        raise ValueError("Độ dài y_true và y_pred phải bằng nhau.")
    if not y_true:
        return EvaluationMetrics(accuracy=0.0, f1_macro=0.0, f1_weighted=0.0)

    total = len(y_true)
    accuracy = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == yp) / total
    classes = sorted(set(y_true) | set(y_pred))

    f1_sum = 0.0
    weighted_sum = 0.0
    for cls in classes:
        tp = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == cls and yp == cls)
        fp = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt != cls and yp == cls)
        fn = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == cls and yp != cls)
        denom = 2 * tp + fp + fn
        f1 = (2 * tp / denom) if denom > 0 else 0.0
        support = tp + fn
        f1_sum += f1
        weighted_sum += f1 * support

    return EvaluationMetrics(
        accuracy=accuracy,
        f1_macro=f1_sum / len(classes),
        f1_weighted=weighted_sum / total,
    )


def _subset_by_indices(dataset: Dataset, indices: list[int]) -> Dataset:
    """Tạo Dataset con từ danh sách chỉ số."""
    rows = [dict(dataset.rows[i]) for i in indices]
    labels = [dataset.labels[i] for i in indices]
    missing_counts = {feat: sum(1 for r in rows if r[feat] is None) for feat in dataset.features}
    return Dataset(
        features=list(dataset.features),
        target=dataset.target,
        feature_types=dict(dataset.feature_types),
        rows=rows,
        labels=labels,
        missing_counts=missing_counts,
    )


def k_fold_cross_validate(
    dataset: Dataset,
    *,
    k: int = 10,
    criterion: Criterion = "id3",
    max_depth: int | None = None,
    min_samples_leaf: int = 1,
    seed: int = 42,
) -> CrossValidationResult:
    """Kiểm chứng chéo k-fold, điền giá trị thiếu bên trong từng fold để tránh rò rỉ."""
    if k < 2:
        raise DataFormatError("Số fold k phải lớn hơn hoặc bằng 2.")
    if len(dataset) < k:
        raise DataFormatError(f"Số mẫu ({len(dataset)}) nhỏ hơn số fold ({k}).")

    indices = list(range(len(dataset)))
    random.Random(seed).shuffle(indices)
    folds = [indices[i::k] for i in range(k)]

    accs: list[float] = []
    f1_macros: list[float] = []
    f1_weighteds: list[float] = []

    for fold_idx in range(k):
        val_idx = folds[fold_idx]
        train_idx = [idx for j, f in enumerate(folds) if j != fold_idx for idx in f]
        train_raw = _subset_by_indices(dataset, train_idx)
        val_raw = _subset_by_indices(dataset, val_idx)

        plan = fit_imputer(train_raw)
        train_clean = apply_imputer(train_raw, plan)
        val_clean = apply_imputer(val_raw, plan)

        tree = build_tree(
            train_clean,
            criterion=criterion,
            max_depth=max_depth,
            min_samples_leaf=min_samples_leaf,
        )
        preds = predict(tree, val_clean.rows)
        metrics = compute_metrics(val_clean.labels, preds)
        accs.append(metrics.accuracy)
        f1_macros.append(metrics.f1_macro)
        f1_weighteds.append(metrics.f1_weighted)

    return CrossValidationResult(
        k=k,
        criterion=criterion,
        accuracies=accs,
        f1_macros=f1_macros,
        f1_weighteds=f1_weighteds,
        mean_accuracy=sum(accs) / k,
        mean_f1_macro=sum(f1_macros) / k,
        mean_f1_weighted=sum(f1_weighteds) / k,
    )
