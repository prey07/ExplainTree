"""Dựng cây quyết định ID3 và C4.5 kèm hàm dự đoán (F2)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from explaintree.data.loader import DataFormatError, Dataset, ValueType
from explaintree.data.threshold import best_numeric_threshold
from explaintree.tree.metrics import gain_ratio, information_gain
from explaintree.tree.node import Node, NodeKind

Criterion = Literal["id3", "c45"]


@dataclass(frozen=True)
class _SplitChoice:
    """Thông tin phép chia tốt nhất được chọn tại một nút."""

    feature: str
    kind: NodeKind
    score: float
    threshold: float | None = None


def _majority_label(counts: dict[str, int]) -> str:
    """Trả về nhãn xuất hiện nhiều nhất; hòa chọn nhỏ nhất theo từ điển để tái lập."""
    max_freq = max(counts.values())
    candidates = [lbl for lbl, freq in counts.items() if freq == max_freq]
    return min(candidates)


def _make_leaf(labels: list[str]) -> Node:
    """Tạo nút lá từ danh sách nhãn."""
    counts = dict(Counter(labels))
    return Node(class_counts=counts, label=_majority_label(counts))


def _has_missing(dataset: Dataset) -> bool:
    """Kiểm tra Dataset còn ô trống chưa điền hay không."""
    return any(val is None for row in dataset.rows for val in row.values())


def _score_categorical(
    values: list[str],
    labels: list[str],
    criterion: Criterion,
    min_samples_leaf: int,
) -> float | None:
    """Tính điểm IG/GR cho cột rời rạc nếu mọi nhánh đều đủ min_samples_leaf."""
    counts = Counter(values)
    if len(counts) < 2 or min(counts.values()) < min_samples_leaf:
        return None
    if criterion == "id3":
        return information_gain(values, labels)
    return gain_ratio(values, labels)


def _score_numeric(
    values: list[float],
    labels: list[str],
    criterion: Criterion,
    min_samples_leaf: int,
) -> tuple[float, float] | None:
    """Tìm ngưỡng tối ưu cho cột liên tục với ràng buộc min_samples_leaf ngay lúc quét."""
    res = best_numeric_threshold(
        values, labels, criterion=criterion, min_samples_leaf=min_samples_leaf
    )
    if res is None:
        return None
    return res.threshold, res.score


def _find_best_split(
    dataset: Dataset,
    available_features: list[str],
    criterion: Criterion,
    min_samples_leaf: int,
    allow_zero_gain: bool,
) -> _SplitChoice | None:
    """Chọn thuộc tính (và ngưỡng nếu numeric) có điểm IG/GR cao nhất."""
    best: _SplitChoice | None = None
    labels = dataset.labels
    def _is_valid(score: float | None) -> bool:
        if score is None:
            return False
        return score >= 0.0 if allow_zero_gain else score > 0.0

    for feat in available_features:
        kind = dataset.feature_types[feat]
        if kind == "categorical":
            cat_vals = [str(row[feat]) for row in dataset.rows]
            score = _score_categorical(cat_vals, labels, criterion, min_samples_leaf)
            if _is_valid(score) and score is not None and (best is None or score > best.score):
                best = _SplitChoice(feature=feat, kind="categorical", score=score)
        else:
            num_vals = [float(v) for row in dataset.rows if isinstance((v := row[feat]), (int, float))]
            num_res = _score_numeric(num_vals, labels, criterion, min_samples_leaf)
            if num_res is not None:
                threshold, score = num_res
                if _is_valid(score) and (best is None or score > best.score):
                    best = _SplitChoice(
                        feature=feat, kind="numeric", score=score, threshold=threshold
                    )
    return best


def _subset_by_indices(dataset: Dataset, indices: list[int]) -> Dataset:
    """Tạo Dataset con từ các chỉ số dòng để đệ quy dựng cây."""
    return Dataset(
        features=dataset.features,
        target=dataset.target,
        feature_types=dataset.feature_types,
        rows=[dataset.rows[i] for i in indices],
        labels=[dataset.labels[i] for i in indices],
    )


def _build_children(
    dataset: Dataset,
    split: _SplitChoice,
    available_features: list[str],
    criterion: Criterion,
    max_depth: int | None,
    min_samples_leaf: int,
    allow_zero_gain: bool,
    depth: int,
) -> dict[str, Node]:
    """Tạo từ điển nhánh con cho nút rời rạc hoặc nút liên tục."""
    children: dict[str, Node] = {}
    if split.kind == "categorical":
        next_features = [f for f in available_features if f != split.feature]
        groups: dict[str, list[int]] = {}
        for idx, row in enumerate(dataset.rows):
            groups.setdefault(str(row[split.feature]), []).append(idx)
        for val_key in sorted(groups):
            sub_ds = _subset_by_indices(dataset, groups[val_key])
            children[val_key] = _grow_node(
                sub_ds,
                next_features,
                criterion,
                max_depth,
                min_samples_leaf,
                allow_zero_gain,
                depth + 1,
            )
        return children

    assert split.threshold is not None
    left_idx = [
        i
        for i, row in enumerate(dataset.rows)
        if isinstance((v := row[split.feature]), (int, float)) and v <= split.threshold
    ]
    right_idx = [
        i
        for i, row in enumerate(dataset.rows)
        if isinstance((v := row[split.feature]), (int, float)) and v > split.threshold
    ]
    children["<="] = _grow_node(
        _subset_by_indices(dataset, left_idx),
        available_features,
        criterion,
        max_depth,
        min_samples_leaf,
        allow_zero_gain,
        depth + 1,
    )
    children[">"] = _grow_node(
        _subset_by_indices(dataset, right_idx),
        available_features,
        criterion,
        max_depth,
        min_samples_leaf,
        allow_zero_gain,
        depth + 1,
    )
    return children


def _grow_node(
    dataset: Dataset,
    available_features: list[str],
    criterion: Criterion,
    max_depth: int | None,
    min_samples_leaf: int,
    allow_zero_gain: bool,
    depth: int,
) -> Node:
    """Đệ quy dựng một nút của cây ID3/C4.5 theo các điều kiện dừng."""
    counts = dict(Counter(dataset.labels))
    maj_label = _majority_label(counts)

    if len(counts) == 1:
        return _make_leaf(dataset.labels)
    if max_depth is not None and depth >= max_depth:
        return _make_leaf(dataset.labels)
    if len(dataset) < 2 * min_samples_leaf or not available_features:
        return _make_leaf(dataset.labels)

    split = _find_best_split(
        dataset, available_features, criterion, min_samples_leaf, allow_zero_gain
    )
    if split is None:
        return _make_leaf(dataset.labels)

    children = _build_children(
        dataset,
        split,
        available_features,
        criterion,
        max_depth,
        min_samples_leaf,
        allow_zero_gain,
        depth,
    )
    return Node(
        class_counts=counts,
        feature=split.feature,
        kind=split.kind,
        threshold=split.threshold,
        children=children,
        majority_label=maj_label,
    )


def build_tree(
    dataset: Dataset,
    *,
    criterion: Criterion = "id3",
    max_depth: int | None = None,
    min_samples_leaf: int = 1,
    allow_zero_gain: bool = False,
) -> Node:
    """Dựng cây quyết định từ Dataset đã điền giá trị thiếu."""
    if len(dataset) == 0:
        raise DataFormatError("Tập dữ liệu rỗng, không thể dựng cây quyết định.")
    if max_depth is not None and max_depth < 0:
        raise DataFormatError("Tham số max_depth phải lớn hơn hoặc bằng 0.")
    if min_samples_leaf < 1:
        raise DataFormatError("Tham số min_samples_leaf phải lớn hơn hoặc bằng 1.")
    if _has_missing(dataset):
        raise DataFormatError("Dữ liệu còn giá trị thiếu. Hãy điền giá trị thiếu trước khi dựng cây.")

    return _grow_node(
        dataset=dataset,
        available_features=list(dataset.features),
        criterion=criterion,
        max_depth=max_depth,
        min_samples_leaf=min_samples_leaf,
        allow_zero_gain=allow_zero_gain,
        depth=0,
    )


def predict_one(root: Node, row: dict[str, ValueType]) -> str:
    """Dự đoán nhãn cho một hồ sơ bằng cách đi từ gốc xuống lá."""
    node = root
    while not node.is_leaf():
        assert node.feature is not None
        val = row.get(node.feature)
        if node.kind == "numeric":
            assert node.threshold is not None
            if not isinstance(val, (int, float)):
                return node.majority_label or ""
            branch_key = "<=" if float(val) <= node.threshold else ">"
            node = node.children[branch_key]
        else:
            key = str(val)
            if key not in node.children:
                # Giá trị rời rạc chưa gặp lúc huấn luyện -> dùng nhãn đa số của nút hiện tại.
                return node.majority_label or ""
            node = node.children[key]
    return node.label or ""


def predict(root: Node, rows: list[dict[str, ValueType]]) -> list[str]:
    """Dự đoán nhãn cho danh sách hồ sơ."""
    return [predict_one(root, row) for row in rows]
