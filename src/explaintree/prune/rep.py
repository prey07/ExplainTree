"""Cắt tỉa giảm lỗi (Reduced Error Pruning - REP) cho cây quyết định (F3)."""

from __future__ import annotations

import copy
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


def _accuracy(tree: Node, dataset: Dataset) -> float:
    """Tính tỷ lệ dự đoán đúng trên một Dataset."""
    if len(dataset) == 0:
        return 0.0
    preds = predict(tree, dataset.rows)
    correct = sum(1 for p, y in zip(preds, dataset.labels, strict=True) if p == y)
    return correct / len(dataset)


def _collapse_to_leaf(node: Node) -> Node:
    """Tạo lá mới mang nhãn đa số của nút hiện tại."""
    label = node.majority_label or max(node.class_counts, key=lambda k: node.class_counts[k])
    return Node(class_counts=dict(node.class_counts), label=label)


def _prune_recursive(
    root: Node,
    current: Node,
    val_dataset: Dataset,
    best_acc: float,
) -> tuple[float, int]:
    """Duyệt hậu thứ tự (bottom-up): thử thay nút trong bằng lá nếu không giảm accuracy."""
    if current.is_leaf():
        return best_acc, 0

    pruned_total = 0
    for key in list(current.children.keys()):
        child = current.children[key]
        if not child.is_leaf():
            best_acc, sub_pruned = _prune_recursive(root, child, val_dataset, best_acc)
            pruned_total += sub_pruned

            saved_child = current.children[key]
            current.children[key] = _collapse_to_leaf(saved_child)
            new_acc = _accuracy(root, val_dataset)
            if new_acc >= best_acc:
                best_acc = new_acc
                pruned_total += 1
            else:
                current.children[key] = saved_child

    return best_acc, pruned_total


def reduced_error_prune(tree: Node, val_dataset: Dataset) -> PruneResult:
    """Cắt tỉa giảm lỗi dùng tập kiểm định riêng, không làm tăng số nút."""
    if len(val_dataset) == 0:
        raise DataFormatError("Tập kiểm định rỗng, không thể cắt tỉa giảm lỗi.")

    nodes_before = tree.count_nodes()
    leaves_before = tree.count_leaves()
    acc_before = _accuracy(tree, val_dataset)

    working_tree = copy.deepcopy(tree)
    best_acc, pruned_count = _prune_recursive(working_tree, working_tree, val_dataset, acc_before)

    # Thử thay cả gốc bằng lá nếu không làm giảm độ chính xác trên tập kiểm định.
    if not working_tree.is_leaf():
        root_leaf = _collapse_to_leaf(working_tree)
        root_leaf_acc = _accuracy(root_leaf, val_dataset)
        if root_leaf_acc >= best_acc:
            working_tree = root_leaf
            best_acc = root_leaf_acc
            pruned_count += 1

    return PruneResult(
        tree=working_tree,
        nodes_before=nodes_before,
        nodes_after=working_tree.count_nodes(),
        leaves_before=leaves_before,
        leaves_after=working_tree.count_leaves(),
        val_acc_before=acc_before,
        val_acc_after=best_acc,
        pruned_count=pruned_count,
    )
