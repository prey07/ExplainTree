"""Cắt tỉa giảm lỗi (Reduced Error Pruning - REP) cho cây quyết định (F3)."""

from __future__ import annotations

from dataclasses import dataclass, replace

from explaintree.data.loader import DataFormatError, Dataset
from explaintree.tree.builder import predict
from explaintree.tree.node import Node


@dataclass(frozen=True)
class PruneResult:
    """Kết quả cắt tỉa kèm so sánh trước và sau."""

    tree: Node
    nodes_before: int
    nodes_after: int
    leaves_before: int
    leaves_after: int
    val_acc_before: float
    val_acc_after: float
    pruned_count: int


def _accuracy(tree: Node, dataset: Dataset) -> float:
    """Tính tỷ lệ dự đoán đúng trên một Dataset.

    Ví dụ: đoán đúng 3/4 mẫu trả về ``0.75``.
    """
    if len(dataset) == 0:
        return 0.0
    preds = predict(tree, dataset.rows)
    correct = 0
    for pred, target in zip(preds, dataset.labels, strict=True):
        if pred == target:
            correct += 1
    return correct / len(dataset)


def _collapse_to_leaf(node: Node) -> Node:
    """Tạo lá mới mang nhãn đa số của nút hiện tại.

    Ví dụ: nút có ``{'yes': 3, 'no': 1}`` tạo lá ``label='yes'``.
    """
    label = node.majority_label
    if label is None:
        best_label = ""
        best_count = -1
        for lbl, cnt in node.class_counts.items():
            if cnt > best_count:
                best_count = cnt
                best_label = lbl
        label = best_label
    return Node(class_counts=dict(node.class_counts), label=label)


def _prune_bottom_up(node: Node, val: Dataset) -> tuple[Node, int]:
    """Cắt tỉa cây con tại node, trả về (cây mới, số lần cắt), không sửa cây gốc.

    Chỉ cần xét các mẫu kiểm định đi tới node, vì cắt ở đây không ảnh hưởng mẫu khác.
    Ví dụ: 4 mẫu tới node, cây con đúng 2, lá đa số đúng 3 thì thay node bằng lá.
    """
    if node.is_leaf():
        return node, 0
    # 1. Cắt tỉa các con trước (hậu thứ tự), mỗi con chỉ nhận mẫu của nhánh nó.
    new_children: dict[str, Node] = {}
    pruned = 0
    for key, child in node.children.items():
        new_children[key], count = _prune_bottom_up(child, _rows_of_branch(node, key, val))
        pruned += count
    subtree = replace(node, children=new_children)
    # 2. So cây con ĐÃ cắt tỉa với một lá nhãn đa số.
    leaf = _collapse_to_leaf(node)
    if _accuracy(leaf, val) >= _accuracy(subtree, val):
        return leaf, pruned + 1
    return subtree, pruned


def _rows_of_branch(node: Node, key: str, val: Dataset) -> Dataset:
    """Lọc các mẫu kiểm định đi vào nhánh key của node."""
    assert node.feature is not None
    keep: list[int] = []
    for idx, row in enumerate(val.rows):
        value = row[node.feature]
        if node.kind == "numeric":
            assert node.threshold is not None and isinstance(value, (int, float))
            branch = "<=" if value <= node.threshold else ">"
        else:
            branch = str(value)
        if branch == key:
            keep.append(idx)
    return replace(val, rows=[val.rows[i] for i in keep], labels=[val.labels[i] for i in keep])


def reduced_error_prune(tree: Node, val_dataset: Dataset) -> PruneResult:
    """Cắt tỉa giảm lỗi dùng tập kiểm định riêng, không làm tăng số nút.

    Ví dụ: cây 3 nút có nhánh con nhiễu trên ``val_dataset`` được rút gọn còn 1 lá.
    """
    if len(val_dataset) == 0:
        raise DataFormatError("Tập kiểm định rỗng, không thể cắt tỉa giảm lỗi.")

    nodes_before = tree.count_nodes()
    leaves_before = tree.count_leaves()
    acc_before = _accuracy(tree, val_dataset)

    new_tree, pruned_count = _prune_bottom_up(tree, val_dataset)

    return PruneResult(
        tree=new_tree,
        nodes_before=nodes_before,
        nodes_after=new_tree.count_nodes(),
        leaves_before=leaves_before,
        leaves_after=new_tree.count_leaves(),
        val_acc_before=acc_before,
        val_acc_after=_accuracy(new_tree, val_dataset),
        pruned_count=pruned_count,
    )
