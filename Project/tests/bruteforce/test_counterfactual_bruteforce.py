"""Kiểm thử đối chứng vét cạn cho phản thực tế tối tiểu (F5, T4)."""

from __future__ import annotations

import itertools

from explaintree.data import load_csv
from explaintree.data.loader import ValueType
from explaintree.explain import find_counterfactual
from explaintree.tree import build_tree, predict_one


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
