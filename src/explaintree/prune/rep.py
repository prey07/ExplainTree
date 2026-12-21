"""Cắt tỉa giảm lỗi (Reduced Error Pruning - REP) cho cây quyết định (F3)."""

from __future__ import annotations

from dataclasses import dataclass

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


@dataclass(frozen=True)
class _PruneState:
    """Trạng thái cây, độ chính xác và số nút đã cắt tỉa hiện tại."""

    tree: Node
    accuracy: float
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


def _replace_node(node: Node, target: Node, replacement: Node) -> Node:
    """Tạo bản sao cây mới có ``target`` được thay bằng ``replacement``, không sửa tại chỗ.

    Ví dụ: thay nút con bên trái bằng một lá mới và giữ nguyên các nhánh khác.
    """
    if node is target:
        return replacement
    if node.is_leaf():
        return node
    new_children: dict[str, Node] = {}
    for key, child in node.children.items():
        new_children[key] = _replace_node(child, target, replacement)
    return Node(
        class_counts=dict(node.class_counts),
        label=node.label,
        feature=node.feature,
        kind=node.kind,
        threshold=node.threshold,
        children=new_children,
        majority_label=node.majority_label,
    )


def _prune_bottom_up(current: Node, state: _PruneState, val_dataset: Dataset) -> _PruneState:
    """Duyệt hậu thứ tự (bottom-up): thử thay nút trong bằng lá mới nếu không giảm accuracy.

    Ví dụ: nếu thay nút con thành lá giúp accuracy kiểm định tăng từ 0.5 lên 0.75 thì giữ lá.
    """
    if current.is_leaf():
        return state

    next_state = state
    for key in list(current.children.keys()):
        child = current.children[key]
        if not child.is_leaf():
            next_state = _prune_bottom_up(child, next_state, val_dataset)

    candidate_tree = _replace_node(next_state.tree, current, _collapse_to_leaf(current))
    candidate_acc = _accuracy(candidate_tree, val_dataset)
    if candidate_acc >= next_state.accuracy:
        return _PruneState(
            tree=candidate_tree,
            accuracy=candidate_acc,
            pruned_count=next_state.pruned_count + 1,
        )
    return next_state


def reduced_error_prune(tree: Node, val_dataset: Dataset) -> PruneResult:
    """Cắt tỉa giảm lỗi dùng tập kiểm định riêng, không làm tăng số nút.

    Ví dụ: cây 3 nút có nhánh con nhiễu trên ``val_dataset`` được rút gọn còn 1 lá.
    """
    if len(val_dataset) == 0:
        raise DataFormatError("Tập kiểm định rỗng, không thể cắt tỉa giảm lỗi.")

    nodes_before = tree.count_nodes()
    leaves_before = tree.count_leaves()
    acc_before = _accuracy(tree, val_dataset)

    initial_state = _PruneState(tree=tree, accuracy=acc_before, pruned_count=0)
    final_state = _prune_bottom_up(tree, initial_state, val_dataset)

    return PruneResult(
        tree=final_state.tree,
        nodes_before=nodes_before,
        nodes_after=final_state.tree.count_nodes(),
        leaves_before=leaves_before,
        leaves_after=final_state.tree.count_leaves(),
        val_acc_before=acc_before,
        val_acc_after=final_state.accuracy,
        pruned_count=final_state.pruned_count,
    )
