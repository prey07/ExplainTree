"""Dựng cây quyết định ID3 và C4.5 kèm hàm dự đoán (F2)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from explaintree.data.loader import DataFormatError, Dataset, ValueType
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


@dataclass(frozen=True)
class _NodeTask:
    """Trạng thái dữ liệu, thuộc tính còn lại và độ sâu tại một nút đang dựng."""

    dataset: Dataset
    features: list[str]
    depth: int


def _majority_label(counts: dict[str, int]) -> str:
    """Trả về nhãn xuất hiện nhiều nhất; hòa chọn nhỏ nhất theo từ điển.

    Ví dụ: ``{'yes': 2, 'no': 2}`` trả về ``'no'``.
    """
    max_freq = max(counts.values())
    candidates: list[str] = []
    for lbl, freq in counts.items():
        if freq == max_freq:
            candidates.append(lbl)
    return min(candidates)


def _make_leaf(labels: list[str]) -> Node:
    """Tạo nút lá từ danh sách nhãn.

    Ví dụ: ``['yes', 'yes', 'no']`` tạo lá ``label='yes'``.
    """
    counts = dict(Counter(labels))
    return Node(class_counts=counts, label=_majority_label(counts))


def _has_missing(dataset: Dataset) -> bool:
    """Kiểm tra Dataset còn ô trống chưa điền hay không.

    Ví dụ: bảng có 1 ô ``None`` trả về ``True``.
    """
    for row in dataset.rows:
        for val in row.values():
            if val is None:
                return True
    return False


@dataclass(frozen=True)
class TreeConfig:
    """Cấu hình dựng cây quyết định."""

    criterion: Criterion = "id3"
    max_depth: int | None = None
    min_samples_leaf: int = 1
    allow_zero_gain: bool = False


class TreeBuilder:
    """Bộ dựng cây quyết định ID3/C4.5 đóng gói cấu hình để tránh truyền lặp tham số."""

    def __init__(self, config: TreeConfig) -> None:
        """Khởi tạo bộ dựng cây với cấu hình ``TreeConfig``.

        Ví dụ: ``TreeBuilder(TreeConfig('id3', max_depth=3, min_samples_leaf=2))``.
        """
        self.criterion = config.criterion
        self.max_depth = config.max_depth
        self.min_samples_leaf = config.min_samples_leaf
        self.allow_zero_gain = config.allow_zero_gain

    def _is_valid_score(self, score: float | None) -> bool:
        """Kiểm tra điểm chia nhánh có hợp lệ theo ``allow_zero_gain`` hay không.

        Ví dụ: với ``allow_zero_gain=False``, ``0.0`` trả về ``False``; ``0.5`` trả về ``True``.
        """
        if score is None:
            return False
        if self.allow_zero_gain:
            return score >= 0.0
        return score > 0.0

    def _score_categorical(self, dataset: Dataset, feat: str) -> _SplitChoice | None:
        """Tính điểm phép chia cho một thuộc tính rời rạc.

        Ví dụ: cột có 2 giá trị ``['a','a','b','b']`` và nhãn thuần trả về ``score=1.0``.
        """
        cat_vals: list[str] = []
        for row in dataset.rows:
            cat_vals.append(str(row[feat]))
        counts = Counter(cat_vals)
        if len(counts) < 2 or min(counts.values()) < self.min_samples_leaf:
            return None
        score = (
            information_gain(cat_vals, dataset.labels)
            if self.criterion == "id3"
            else gain_ratio(cat_vals, dataset.labels)
        )
        return _SplitChoice(feature=feat, kind="categorical", score=score)

    def _score_numeric(self, dataset: Dataset, feat: str) -> _SplitChoice | None:
        """Tính điểm phép chia và ngưỡng tối ưu cho một thuộc tính liên tục.

        Ví dụ: cột số ``[1, 2, 10, 12]`` với nhãn ``['no','no','yes','yes']`` trả về ngưỡng ``6.0``.
        """
        from explaintree.data.threshold import best_numeric_threshold

        num_vals: list[float] = []
        for row in dataset.rows:
            val = row[feat]
            if isinstance(val, (int, float)):
                num_vals.append(float(val))
        res = best_numeric_threshold(
            num_vals, dataset.labels, criterion=self.criterion, min_samples_leaf=self.min_samples_leaf
        )
        if res is None:
            return None
        return _SplitChoice(feature=feat, kind="numeric", score=res.score, threshold=res.threshold)

    def _find_best_split(self, dataset: Dataset, features: list[str]) -> _SplitChoice | None:
        """Chọn thuộc tính (và ngưỡng nếu numeric) có điểm cao nhất.

        Ví dụ: so sánh 2 cột có điểm ``0.3`` và ``0.8`` sẽ trả về cột ``0.8``.
        """
        best: _SplitChoice | None = None
        for feat in features:
            choice = (
                self._score_categorical(dataset, feat)
                if dataset.feature_types[feat] == "categorical"
                else self._score_numeric(dataset, feat)
            )
            if choice is None or not self._is_valid_score(choice.score):
                continue
            if best is None or choice.score > best.score:
                best = choice
        return best

    def _subset(self, dataset: Dataset, indices: list[int]) -> Dataset:
        """Tạo Dataset con từ danh sách chỉ số dòng.

        Ví dụ: ``indices=[0, 2]`` trả về Dataset gồm 2 dòng tương ứng.
        """
        sub_rows: list[dict[str, ValueType]] = []
        sub_labels: list[str] = []
        for idx in indices:
            sub_rows.append(dataset.rows[idx])
            sub_labels.append(dataset.labels[idx])
        return Dataset(
            features=dataset.features,
            target=dataset.target,
            feature_types=dataset.feature_types,
            rows=sub_rows,
            labels=sub_labels,
        )

    def _partition_indices(self, dataset: Dataset, split: _SplitChoice) -> dict[str, list[int]]:
        """Phân nhóm chỉ số dòng theo từng nhánh của phép chia.

        Ví dụ: phép chia số với ngưỡng ``5.0`` trả về dict gồm hai khóa ``'<='`` và ``'>'``.
        """
        groups: dict[str, list[int]] = {}
        if split.kind == "categorical":
            for idx, row in enumerate(dataset.rows):
                key = str(row[split.feature])
                groups.setdefault(key, []).append(idx)
            return groups

        assert split.threshold is not None
        groups = {"<=": [], ">": []}
        for idx, row in enumerate(dataset.rows):
            val = row[split.feature]
            if isinstance(val, (int, float)):
                branch_key = "<=" if float(val) <= split.threshold else ">"
                groups[branch_key].append(idx)
        return groups

    def _build_children(self, task: _NodeTask, split: _SplitChoice) -> dict[str, Node]:
        """Dựng từ điển các nút con bằng cách gom chung một vòng lặp cho mọi nhánh.

        Ví dụ: nút số có 2 nhánh ``'<='`` và ``'>'`` gọi đệ quy ``grow`` cho từng nhánh.
        """
        groups = self._partition_indices(task.dataset, split)
        next_features = task.features
        if split.kind == "categorical":
            next_features = []
            for feat in task.features:
                if feat != split.feature:
                    next_features.append(feat)

        children: dict[str, Node] = {}
        for branch_key in sorted(groups):
            sub_ds = self._subset(task.dataset, groups[branch_key])
            children[branch_key] = self.grow(_NodeTask(sub_ds, next_features, task.depth + 1))
        return children

    def grow(self, task: _NodeTask) -> Node:
        """Đệ quy dựng một nút của cây ID3/C4.5 theo các điều kiện dừng.

        Ví dụ: nếu ``task.dataset`` chỉ còn 1 nhãn thì trả về nút lá ngay.
        """
        counts = dict(Counter(task.dataset.labels))
        if len(counts) == 1:
            return _make_leaf(task.dataset.labels)
        if self.max_depth is not None and task.depth >= self.max_depth:
            return _make_leaf(task.dataset.labels)
        if len(task.dataset) < 2 * self.min_samples_leaf or not task.features:
            return _make_leaf(task.dataset.labels)

        split = self._find_best_split(task.dataset, task.features)
        if split is None:
            return _make_leaf(task.dataset.labels)

        children = self._build_children(task, split)
        return Node(
            class_counts=counts,
            feature=split.feature,
            kind=split.kind,
            threshold=split.threshold,
            children=children,
            majority_label=_majority_label(counts),
        )


def build_tree(
    dataset: Dataset,
    *,
    criterion: Criterion = "id3",
    max_depth: int | None = None,
    min_samples_leaf: int = 1,
    allow_zero_gain: bool = False,
) -> Node:
    """Dựng cây quyết định từ Dataset đã điền giá trị thiếu.

    Ví dụ: ``build_tree(ds, criterion='id3', max_depth=3)`` trả về nút gốc ``Node``.
    """
    if len(dataset) == 0:
        raise DataFormatError("Tập dữ liệu rỗng, không thể dựng cây quyết định.")
    if max_depth is not None and max_depth < 0:
        raise DataFormatError("Tham số max_depth phải lớn hơn hoặc bằng 0.")
    if min_samples_leaf < 1:
        raise DataFormatError("Tham số min_samples_leaf phải lớn hơn hoặc bằng 1.")
    if _has_missing(dataset):
        raise DataFormatError("Dữ liệu còn giá trị thiếu. Hãy điền giá trị thiếu trước khi dựng cây.")

    config = TreeConfig(criterion, max_depth, min_samples_leaf, allow_zero_gain)
    return TreeBuilder(config).grow(_NodeTask(dataset, list(dataset.features), 0))


def predict_one(root: Node, row: dict[str, ValueType]) -> str:
    """Dự đoán nhãn cho một hồ sơ bằng cách đi từ gốc xuống lá.

    Ví dụ: với cây ``x <= 5 -> A; x > 5 -> B`` và ``{'x': 3.0}``, trả về ``'A'``.
    """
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
                return node.majority_label or ""
            node = node.children[key]
    return node.label or ""


def predict(root: Node, rows: list[dict[str, ValueType]]) -> list[str]:
    """Dự đoán nhãn cho danh sách hồ sơ.

    Ví dụ: truyền 2 hồ sơ trả về danh sách 2 nhãn dự đoán tương ứng.
    """
    results: list[str] = []
    for row in rows:
        results.append(predict_one(root, row))
    return results
