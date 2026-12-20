"""Kiểm thử đơn vị cho module cây quyết định ID3 và C4.5 (F2)."""

from __future__ import annotations

import pytest

from explaintree.data import DataFormatError, Dataset, load_csv
from explaintree.tree import (
    Node,
    build_tree,
    entropy,
    gain_ratio,
    information_gain,
    predict,
    predict_one,
    split_info,
)


def test_metrics_basic_and_edges() -> None:
    assert entropy([]) == 0.0
    assert entropy(["a", "a", "a"]) == 0.0
    assert entropy(["a", "b"]) == pytest.approx(1.0)

    assert information_gain([], []) == 0.0
    assert information_gain(["1", "1", "2", "2"], ["a", "b", "a", "b"]) == pytest.approx(0.0)
    assert information_gain(["1", "1", "2", "2"], ["a", "a", "b", "b"]) == pytest.approx(1.0)

    assert split_info([]) == 0.0
    assert split_info(["x", "x", "x"]) == 0.0
    assert split_info(["x", "x", "y", "y"]) == pytest.approx(1.0)

    assert gain_ratio(["x", "x"], ["a", "b"]) == 0.0
    assert gain_ratio(["1", "1", "2", "2"], ["a", "a", "b", "b"]) == pytest.approx(1.0)

    with pytest.raises(ValueError):
        information_gain(["1", "2"], ["a"])


def test_node_helpers_and_to_dict() -> None:
    leaf_yes = Node(class_counts={"yes": 2}, label="yes")
    leaf_no = Node(class_counts={"no": 1}, label="no")
    root = Node(
        class_counts={"yes": 2, "no": 1},
        feature="score",
        kind="numeric",
        threshold=5.0,
        children={"<=": leaf_no, ">": leaf_yes},
        majority_label="yes",
    )

    assert leaf_yes.is_leaf()
    assert not root.is_leaf()
    assert root.count_nodes() == 3
    assert root.count_leaves() == 2
    assert root.depth() == 1

    serialized = root.to_dict()
    assert serialized["is_leaf"] is False
    assert serialized["feature"] == "score"
    assert serialized["threshold"] == 5.0


def test_build_tree_categorical_and_mixed() -> None:
    csv_text = (
        "outlook,temp,play\n"
        "sunny,30,no\n"
        "sunny,28,no\n"
        "rain,18,yes\n"
        "rain,20,yes\n"
        "overcast,25,yes\n"
        "overcast,22,yes\n"
    )
    ds = load_csv(csv_text, target_column="play", from_text=True)

    tree_id3 = build_tree(ds, criterion="id3")
    tree_c45 = build_tree(ds, criterion="c45")

    assert predict(tree_id3, ds.rows) == ds.labels
    assert predict(tree_c45, ds.rows) == ds.labels
    assert tree_id3.count_leaves() >= 2

    # Gặp giá trị rời rạc chưa thấy lúc huấn luyện -> fallback về nhãn đa số.
    assert predict_one(tree_id3, {"outlook": "snow", "temp": 0.0}) == tree_id3.majority_label


def test_build_tree_numeric_and_missing_at_predict() -> None:
    csv_text = "x,y\n1,no\n2,no\n10,yes\n12,yes\n"
    ds = load_csv(csv_text, target_column="y", from_text=True)
    tree = build_tree(ds, criterion="id3")

    assert tree.kind == "numeric"
    assert tree.threshold == pytest.approx(6.0)
    assert predict_one(tree, {"x": 3.0}) == "no"
    assert predict_one(tree, {"x": 9.0}) == "yes"
    assert predict_one(tree, {"x": None}) == tree.majority_label


def test_build_tree_depth_and_min_samples_leaf() -> None:
    csv_text = "a,b,y\n0,0,no\n0,1,yes\n1,0,yes\n1,1,no\n"
    ds = load_csv(csv_text, target_column="y", from_text=True)

    stump = build_tree(ds, max_depth=0)
    assert stump.is_leaf()
    assert stump.depth() == 0

    depth_1 = build_tree(ds, max_depth=1)
    assert depth_1.depth() <= 1

    min_leaf_3 = build_tree(ds, min_samples_leaf=3)
    assert min_leaf_3.is_leaf()


def test_build_tree_validation_errors() -> None:
    empty_ds = Dataset(features=["x"], target="y", feature_types={"x": "numeric"}, rows=[], labels=[])
    with pytest.raises(DataFormatError, match="rỗng"):
        build_tree(empty_ds)

    valid_ds = load_csv("x,y\n1,a\n2,b\n", "y", from_text=True)
    with pytest.raises(DataFormatError, match="max_depth"):
        build_tree(valid_ds, max_depth=-1)
    with pytest.raises(DataFormatError, match="min_samples_leaf"):
        build_tree(valid_ds, min_samples_leaf=0)

    missing_ds = load_csv("x,y\n?,a\n2,b\n", "y", from_text=True)
    with pytest.raises(DataFormatError, match="giá trị thiếu"):
        build_tree(missing_ds)
