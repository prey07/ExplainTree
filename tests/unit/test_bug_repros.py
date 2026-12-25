"""Kiểm thử tái hiện 5 lỗi Nhóm 1 (xác nhận FAIL trước khi sửa, PASS sau khi sửa)."""

from __future__ import annotations

import itertools

import pytest

from explaintree.data import DataFormatError, Dataset, best_numeric_threshold
from explaintree.eval import compute_metrics
from explaintree.explain import extract_rules, find_counterfactual, predict_with_rules
from explaintree.tree import Node, build_tree, predict_one


def test_1_1_min_samples_leaf_skips_invalid_and_keeps_valid_threshold() -> None:
    values = [float(i) for i in range(1, 11)]
    labels = ["a"] + ["b"] * 3 + ["a"] + ["b"] * 5
    ds = Dataset(
        features=["x"],
        target="y",
        feature_types={"x": "numeric"},
        rows=[{"x": v} for v in values],
        labels=labels,
    )
    tree_1 = build_tree(ds, criterion="id3", min_samples_leaf=1)
    assert tree_1.threshold == pytest.approx(1.5)

    # Với min_samples_leaf=3, ngưỡng 1.5 bị loại nhưng ngưỡng 3.5 (hoặc 4.5/5.5) vẫn hợp lệ.
    res = best_numeric_threshold(values, labels, criterion="id3", min_samples_leaf=3)
    assert res is not None
    tree_3 = build_tree(ds, criterion="id3", min_samples_leaf=3)
    assert tree_3.count_leaves() >= 2


def test_1_2_counterfactual_accumulates_numeric_interval() -> None:
    root = Node(
        class_counts={"A": 2, "B": 1},
        feature="x",
        kind="numeric",
        threshold=5.0,
        majority_label="A",
        children={
            "<=": Node(class_counts={"A": 1}, label="A"),
            ">": Node(
                class_counts={"A": 1, "B": 1},
                feature="x",
                kind="numeric",
                threshold=7.0,
                majority_label="A",
                children={
                    "<=": Node(class_counts={"B": 1}, label="B"),
                    ">": Node(class_counts={"A": 1}, label="A"),
                },
            ),
        },
    )
    cf = find_counterfactual(root, {"x": 2.0}, target_label="B")
    assert cf is not None
    assert cf.num_changes == 1
    text = cf.to_vietnamese()
    assert "5" in text and "7" in text


def test_1_3_rules_preserve_high_precision_threshold() -> None:
    tree = Node(
        class_counts={"A": 1, "B": 1},
        feature="w",
        kind="numeric",
        threshold=123457.5,
        majority_label="A",
        children={
            "<=": Node(class_counts={"A": 1}, label="A"),
            ">": Node(class_counts={"B": 1}, label="B"),
        },
    )
    rules = extract_rules(tree)
    row: dict[str, float | str | None] = {"w": 123458.0}
    assert predict_one(tree, row) == "B"
    assert predict_with_rules(rules, row) == "B"


def test_1_4_parity_default_and_allow_zero_gain() -> None:
    for n in (3, 4):
        feats = [f"x{i+1}" for i in range(n)]
        rows = []
        labels = []
        for bits in itertools.product(["0", "1"], repeat=n):
            rows.append(dict(zip(feats, bits, strict=True)))
            labels.append(str(sum(int(b) for b in bits) % 2))
        ds = Dataset(
            features=feats,
            target="y",
            feature_types={f: "categorical" for f in feats},
            rows=rows,  # type: ignore[arg-type]
            labels=labels,
        )
        assert build_tree(ds).count_leaves() == 1
        parity_tree = build_tree(ds, allow_zero_gain=True)
        assert parity_tree.count_leaves() == 2**n


def test_1_5_compute_metrics_f1_macro_uses_union_of_labels() -> None:
    metrics = compute_metrics(["a", "a"], ["a", "b"])
    # Lớp a: tp=1, fp=0, fn=1 -> F1 = 2/3. Lớp b: tp=0, fp=1, fn=0 -> F1 = 0.
    # F1-macro = (2/3 + 0) / 2 = 1/3.
    assert metrics.f1_macro == pytest.approx(1.0 / 3.0)


def test_build_tree_rejects_text_in_numeric_column() -> None:
    # Dataset dựng tay có thể sai kiểu; phải báo lỗi rõ thay vì lệch số dòng với nhãn.
    ds = Dataset(
        features=["x"],
        target="y",
        feature_types={"x": "numeric"},
        rows=[{"x": 1.0}, {"x": "abc"}],
        labels=["a", "b"],
    )
    with pytest.raises(DataFormatError, match="Cột số 'x'"):
        build_tree(ds)
