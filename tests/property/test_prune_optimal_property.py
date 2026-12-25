"""Kiểm thử thuộc tính cho cắt tỉa giảm lỗi: so với vét cạn mọi cách cắt cây (F3)."""

from __future__ import annotations

import itertools
from dataclasses import replace

from hypothesis import given
from hypothesis import strategies as st

from explaintree.data import Dataset
from explaintree.prune import reduced_error_prune
from explaintree.tree import Node, build_tree, predict

ROWS = st.lists(
    st.tuples(
        st.sampled_from("abc"),
        st.integers(min_value=0, max_value=4),
        st.sampled_from(["0", "1"]),
    ),
    min_size=3,
    max_size=10,
)


def _dataset(rows: list[tuple[str, int, str]]) -> Dataset:
    return Dataset(
        features=["a", "n"],
        target="y",
        feature_types={"a": "categorical", "n": "numeric"},
        rows=[{"a": a, "n": float(n)} for a, n, _ in rows],
        labels=[y for _, _, y in rows],
    )


def _correct(tree: Node, ds: Dataset) -> int:
    return sum(p == y for p, y in zip(predict(tree, ds.rows), ds.labels, strict=True))


def _all_prunings(node: Node) -> list[Node]:
    """Liệt kê mọi cây thu được bằng cách thay một số nút trong thành lá."""
    if node.is_leaf():
        return [node]
    result = [Node(class_counts=node.class_counts, label=node.majority_label)]
    keys = list(node.children)
    for combo in itertools.product(*(_all_prunings(node.children[k]) for k in keys)):
        result.append(replace(node, children=dict(zip(keys, combo, strict=True))))
    return result


@given(train=ROWS, val=ROWS)
def test_prune_matches_bruteforce(
    train: list[tuple[str, int, str]], val: list[tuple[str, int, str]]
) -> None:
    val_ds = _dataset(val)
    tree = build_tree(_dataset(train), max_depth=3)
    candidates = _all_prunings(tree)
    best = max(_correct(t, val_ds) for t in candidates)
    fewest = min(t.count_nodes() for t in candidates if _correct(t, val_ds) == best)

    result = reduced_error_prune(tree, val_ds)
    assert _correct(result.tree, val_ds) == best
    assert result.nodes_after == fewest
    assert result.val_acc_after >= result.val_acc_before


@given(train=ROWS, val=ROWS)
def test_prune_twice_changes_nothing(
    train: list[tuple[str, int, str]], val: list[tuple[str, int, str]]
) -> None:
    val_ds = _dataset(val)
    tree = build_tree(_dataset(train))
    before = tree.to_dict()
    once = reduced_error_prune(tree, val_ds)
    twice = reduced_error_prune(once.tree, val_ds)
    assert twice.tree.to_dict() == once.tree.to_dict()
    assert twice.pruned_count == 0
    # Cây gốc phải được giữ nguyên để giao diện so sánh trước và sau.
    assert tree.to_dict() == before
