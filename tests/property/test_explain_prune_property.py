"""Kiểm thử thuộc tính (Hypothesis) cho F3 (cắt tỉa) và F4 (quy tắc giống cây)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from explaintree.data import Dataset
from explaintree.explain import extract_rules, predict_with_rules
from explaintree.prune import reduced_error_prune
from explaintree.tree import Node, build_tree, predict, predict_one


@given(
    thr=st.one_of(
        st.floats(min_value=1e5, max_value=1e8, allow_nan=False, allow_infinity=False),
        st.floats(min_value=1e-6, max_value=1e-3, allow_nan=False, allow_infinity=False),
    ),
    offset=st.sampled_from([-1.0, 0.0, 1.0]),
)
def test_rules_match_tree_extreme_thresholds(thr: float, offset: float) -> None:
    tree = Node(
        class_counts={"A": 1, "B": 1},
        feature="w",
        kind="numeric",
        threshold=thr,
        majority_label="A",
        children={
            "<=": Node(class_counts={"A": 1}, label="A"),
            ">": Node(class_counts={"B": 1}, label="B"),
        },
    )
    rules = extract_rules(tree)
    step = max(abs(thr) * 1e-6, 1e-9)
    row: dict[str, float | str | None] = {"w": thr + offset * step}
    assert predict_with_rules(rules, row) == predict_one(tree, row)


@given(
    rows=st.lists(
        st.tuples(
            st.sampled_from(["0", "1"]),
            st.sampled_from(["x", "y"]),
            st.sampled_from(["pos", "neg"]),
        ),
        min_size=4,
        max_size=20,
    )
)
def test_rules_match_tree_and_prune_monotonic(rows: list[tuple[str, str, str]]) -> None:
    ds = Dataset(
        features=["a", "b"],
        target="y",
        feature_types={"a": "categorical", "b": "categorical"},
        rows=[{"a": a, "b": b} for a, b, _ in rows],
        labels=[y for _, _, y in rows],
    )
    tree = build_tree(ds)
    rules = extract_rules(tree)

    for row, pred in zip(ds.rows, predict(tree, ds.rows), strict=True):
        assert predict_with_rules(rules, row) == pred

    pruned = reduced_error_prune(tree, ds)
    assert pruned.nodes_after <= pruned.nodes_before
    assert pruned.leaves_after <= pruned.leaves_before
