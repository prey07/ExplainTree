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
    """Các dòng đi tới nút (theo chỉ số), thuộc tính còn lại và độ sâu tại một nút đang dựng."""

    indices: list[int]
    features: list[str]
    depth: int


def _majority_label(counts: dict[str, int]) -> str:
    """Trả về nhãn xuất hiện nhiều nhất; hòa chọn nhỏ nhất theo từ điển.

    Ví dụ: ``{'yes': 2, 'no': 2}`` trả về ``'no'``.
    """
    max_freq = max(counts.values())
    return min(lbl for lbl, freq in counts.items() if freq == max_freq)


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


def _read_columns(
    dataset: Dataset,
) -> tuple[dict[str, list[str]], dict[str, list[float]]]:
    """Chuyển bảng từ theo dòng sang theo cột và đổi kiểu đúng một lần cho cả cây.

    Trả về (các cột rời rạc, các cột số). Ví dụ: ``rows=[{'x': 1}, {'x': 2}]`` cho cột số
    ``{'x': [1.0, 2.0]}``.
    """
    text_columns: dict[str, list[str]] = {}
    number_columns: dict[str, list[float]] = {}
    for feat in dataset.features:
        column = [row[feat] for row in dataset.rows]
        if dataset.feature_types[feat] == "categorical":
            text_columns[feat] = [str(val) for val in column]
            continue
        numbers = [float(val) for val in column if isinstance(val, (int, float))]
        if len(numbers) != len(column):
            raise DataFormatError(f"Cột số '{feat}' có giá trị không phải số.")
        number_columns[feat] = numbers
    return text_columns, number_columns


@dataclass(frozen=True)
class TreeConfig:
    """Cấu hình dựng cây quyết định."""

    criterion: Criterion = "id3"
    max_depth: int | None = None
    min_samples_leaf: int = 1
    allow_zero_gain: bool = False


class TreeBuilder:
    """Bộ dựng cây quyết định ID3/C4.5 đóng gói cấu hình để tránh truyền lặp tham số."""

    def __init__(self, dataset: Dataset, config: TreeConfig) -> None:
        """Khởi tạo bộ dựng cây với dữ liệu và cấu hình ``TreeConfig``.

        Ví dụ: ``TreeBuilder(ds, TreeConfig('id3', max_depth=3, min_samples_leaf=2))``.
        """
        self.text_columns, self.number_columns = _read_columns(dataset)
        self.labels = dataset.labels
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

    def _score_categorical(
        self, feat: str, indices: list[int], labels: list[str]
    ) -> _SplitChoice | None:
        """Tính điểm phép chia cho một thuộc tính rời rạc.

        Ví dụ: cột có 2 giá trị ``['a','a','b','b']`` và nhãn thuần trả về ``score=1.0``.
        """
        column = self.text_columns[feat]
        cat_vals = [column[idx] for idx in indices]
        counts = Counter(cat_vals)
        if len(counts) < 2 or min(counts.values()) < self.min_samples_leaf:
            return None
        score = (
            information_gain(cat_vals, labels)
            if self.criterion == "id3"
            else gain_ratio(cat_vals, labels)
        )
        return _SplitChoice(feature=feat, kind="categorical", score=score)

    def _score_numeric(
        self, feat: str, indices: list[int], labels: list[str]
    ) -> _SplitChoice | None:
        """Tính điểm phép chia và ngưỡng tối ưu cho một thuộc tính liên tục.

        Ví dụ: cột số ``[1, 2, 10, 12]`` với nhãn ``['no','no','yes','yes']`` trả về ngưỡng ``6.0``.
        """
        from explaintree.data.threshold import best_numeric_threshold

        column = self.number_columns[feat]
        num_vals = [column[idx] for idx in indices]
        res = best_numeric_threshold(
            num_vals, labels, criterion=self.criterion, min_samples_leaf=self.min_samples_leaf
        )
        if res is None:
            return None
        return _SplitChoice(feature=feat, kind="numeric", score=res.score, threshold=res.threshold)

    def _find_best_split(self, task: _NodeTask, labels: list[str]) -> _SplitChoice | None:
        """Chọn thuộc tính (và ngưỡng nếu numeric) có điểm cao nhất.

        Ví dụ: so sánh 2 cột có điểm ``0.3`` và ``0.8`` sẽ trả về cột ``0.8``.
        """
        best: _SplitChoice | None = None
        for feat in task.features:
            choice = (
                self._score_categorical(feat, task.indices, labels)
                if feat in self.text_columns
                else self._score_numeric(feat, task.indices, labels)
            )
            if choice is None or not self._is_valid_score(choice.score):
                continue
            if best is None or choice.score > best.score:
                best = choice
        return best

    def _partition_indices(self, indices: list[int], split: _SplitChoice) -> dict[str, list[int]]:
        """Phân nhóm chỉ số dòng theo từng nhánh của phép chia.

        Ví dụ: phép chia số với ngưỡng ``5.0`` trả về dict gồm hai khóa ``'<='`` và ``'>'``.
        """
        if split.kind == "categorical":
            groups: dict[str, list[int]] = {}
            text_column = self.text_columns[split.feature]
            for idx in indices:
                groups.setdefault(text_column[idx], []).append(idx)
            return groups

        assert split.threshold is not None
        numbers = self.number_columns[split.feature]
        return {
            "<=": [idx for idx in indices if numbers[idx] <= split.threshold],
            ">": [idx for idx in indices if numbers[idx] > split.threshold],
        }

    def _build_children(self, task: _NodeTask, split: _SplitChoice) -> dict[str, Node]:
        """Dựng từ điển các nút con bằng cách gom chung một vòng lặp cho mọi nhánh.

        Ví dụ: nút số có 2 nhánh ``'<='`` và ``'>'`` gọi đệ quy ``grow`` cho từng nhánh.
        """
        groups = self._partition_indices(task.indices, split)
        next_features = task.features
        if split.kind == "categorical":
            next_features = [feat for feat in task.features if feat != split.feature]

        children: dict[str, Node] = {}
        for branch_key in sorted(groups):
            child_task = _NodeTask(groups[branch_key], next_features, task.depth + 1)
            children[branch_key] = self.grow(child_task)
        return children

    def grow(self, task: _NodeTask) -> Node:
        """Đệ quy dựng một nút của cây ID3/C4.5 theo các điều kiện dừng.

        Ví dụ: nếu các dòng tới nút chỉ còn 1 nhãn thì trả về nút lá ngay.
        """
        labels = [self.labels[idx] for idx in task.indices]
        counts = dict(Counter(labels))
        if len(counts) == 1:
            return _make_leaf(labels)
        if self.max_depth is not None and task.depth >= self.max_depth:
            return _make_leaf(labels)
        if len(labels) < 2 * self.min_samples_leaf or not task.features:
            return _make_leaf(labels)

        split = self._find_best_split(task, labels)
        if split is None:
            return _make_leaf(labels)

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
    all_rows = list(range(len(dataset)))
    return TreeBuilder(dataset, config).grow(_NodeTask(all_rows, list(dataset.features), 0))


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
