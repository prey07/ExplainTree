"""Kiểm thử đối chứng vét cạn cho phản thực tế tối tiểu (F5, T4)."""

from __future__ import annotations

import itertools

from explaintree.data import load_csv
from explaintree.data.loader import ValueType
from explaintree.explain import find_counterfactual
from explaintree.tree import Node, build_tree, predict_one


def _witness_from_change(lo: float | None, hi: float | None) -> float:
    """Sinh một giá trị số thỏa mãn khoảng (lo, hi]."""
    if lo is not None and hi is not None:
        return (lo + hi) / 2.0
    if lo is not None:
        return lo + 1.0
    assert hi is not None
    return hi


def test_counterfactual_repeated_numeric_witness_and_bruteforce() -> None:
    # Cây có thuộc tính số 'x' xuất hiện 2 lần trên đường đi và thuộc tính số 'y'.
    root = Node(
        class_counts={"A": 3, "B": 2},
        feature="x",
        kind="numeric",
        threshold=5.0,
        majority_label="A",
        children={
            "<=": Node(class_counts={"A": 1}, label="A"),
            ">": Node(
                class_counts={"A": 2, "B": 2},
                feature="x",
                kind="numeric",
                threshold=7.0,
                majority_label="A",
                children={
                    "<=": Node(
                        class_counts={"A": 1, "B": 1},
                        feature="y",
                        kind="numeric",
                        threshold=10.0,
                        majority_label="A",
                        children={
                            "<=": Node(class_counts={"A": 1}, label="A"),
                            ">": Node(class_counts={"B": 1}, label="B"),
                        },
                    ),
                    ">": Node(class_counts={"B": 1}, label="B"),
                },
            ),
        },
    )
    grid_x = [2.0, 6.0, 8.0]
    grid_y = [5.0, 12.0]
    for x0 in grid_x:
        for y0 in grid_y:
            row: dict[str, ValueType] = {"x": x0, "y": y0}
            orig = predict_one(root, row)
            target = "B" if orig == "A" else "A"

            min_bf = 999
            for cx in grid_x:
                for cy in grid_y:
                    if predict_one(root, {"x": cx, "y": cy}) == target:
                        diff = int(cx != x0) + int(cy != y0)
                        min_bf = min(min_bf, diff)

            cf = find_counterfactual(root, row, target_label=target)
            assert cf is not None
            assert cf.num_changes == min_bf

            witness = dict(row)
            for ch in cf.changes:
                witness[ch.feature] = _witness_from_change(ch.lower_bound, ch.upper_bound)
            assert predict_one(root, witness) == target


def test_counterfactual_matches_bruteforce_categorical() -> None:
    csv_text = (
        "a,b,c,y\n"
        "0,0,0,no\n"
        "0,0,1,no\n"
        "0,1,0,no\n"
        "0,1,1,yes\n"
        "1,0,0,no\n"
        "1,0,1,yes\n"
        "1,1,0,yes\n"
        "1,1,1,yes\n"
    )
    ds = load_csv(
        csv_text,
        "y",
        from_text=True,
        column_types={"a": "categorical", "b": "categorical", "c": "categorical"},
    )
    tree = build_tree(ds)

    for row in ds.rows:
        orig = predict_one(tree, row)
        target = "yes" if orig == "no" else "no"

        # Vét cạn toàn bộ 2^3 = 8 tổ hợp (a, b, c)
        min_changes = 999
        for combo in itertools.product(["0", "1"], repeat=3):
            cand: dict[str, ValueType] = {"a": combo[0], "b": combo[1], "c": combo[2]}
            if predict_one(tree, cand) == target:
                diff = sum(1 for k in ("a", "b", "c") if str(row[k]) != cand[k])
                min_changes = min(min_changes, diff)

        cf = find_counterfactual(tree, row, target_label=target)
        assert cf is not None
        assert cf.num_changes == min_changes
