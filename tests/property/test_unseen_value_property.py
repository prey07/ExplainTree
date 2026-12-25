"""Kiểm thử thuộc tính: quy tắc giống cây và phản thực tế tối tiểu trên MỌI hồ sơ (F4, F5, T4).

Khác với test cũ, ở đây hồ sơ có thể mang giá trị rời rạc mà nút chưa từng gặp.
"""

from __future__ import annotations

import itertools

from hypothesis import given
from hypothesis import strategies as st

from explaintree.data import Dataset, load_csv
from explaintree.data.loader import ValueType
from explaintree.explain import explain_prediction, extract_rules, find_counterfactual
from explaintree.explain.counterfactual import FeatureChange
from explaintree.tree import Node, build_tree, predict_one

FEATURES = ["a", "b", "n"]
ROWS = st.lists(
    st.tuples(
        st.sampled_from("pqr"),
        st.sampled_from("xyz"),
        st.integers(min_value=0, max_value=3),
        st.sampled_from(["0", "1"]),
    ),
    min_size=3,
    max_size=10,
)


def _fit(rows: list[tuple[str, str, int, str]]) -> tuple[Node, list[dict[str, ValueType]]]:
    """Dựng cây và liệt kê mọi hồ sơ ghép từ các giá trị có trong bảng."""
    ds = Dataset(
        features=FEATURES,
        target="y",
        feature_types={"a": "categorical", "b": "categorical", "n": "numeric"},
        rows=[{"a": a, "b": b, "n": float(n)} for a, b, n, _ in rows],
        labels=[r[3] for r in rows],
    )
    values = [sorted({str(r[i]) for r in rows}) for i in (0, 1)]
    numbers = sorted({float(r[2]) for r in rows})
    space: list[dict[str, ValueType]] = [
        {"a": a, "b": b, "n": n} for a, b, n in itertools.product(values[0], values[1], numbers)
    ]
    return build_tree(ds), space


def _apply(row: dict[str, ValueType], changes: list[FeatureChange]) -> dict[str, ValueType]:
    """Áp các thay đổi được đề xuất vào hồ sơ."""
    new_row = dict(row)
    for change in changes:
        if change.upper_bound is not None:
            new_row[change.feature] = change.upper_bound
        elif change.lower_bound is not None:
            new_row[change.feature] = change.lower_bound + 1.0
        else:
            new_row[change.feature] = change.new_value
    return new_row


@given(rows=ROWS)
def test_exactly_one_rule_matches_every_row(rows: list[tuple[str, str, int, str]]) -> None:
    tree, space = _fit(rows)
    rules = extract_rules(tree)
    stranger: dict[str, ValueType] = {"a": "la", "b": "la", "n": 1.0}
    for row in [*space, stranger]:
        matched = [r for r in rules if r.matches(row)]
        assert len(matched) == 1
        assert matched[0].label == predict_one(tree, row)
        assert explain_prediction(tree, row).rule_text == matched[0].to_vietnamese()


@given(rows=ROWS)
def test_counterfactual_minimal_against_bruteforce(rows: list[tuple[str, str, int, str]]) -> None:
    tree, space = _fit(rows)
    domains = {f: sorted({str(r[f]) for r in space}) for f in ("a", "b")}
    labels = {id(row): predict_one(tree, row) for row in space}
    for row in space:
        costs = [
            sum(row[f] != other[f] for f in FEATURES)
            for other in space
            if labels[id(other)] != labels[id(row)]
        ]
        found = find_counterfactual(tree, row, domains=domains)
        if not costs:
            assert found is None
            continue
        assert found is not None
        assert found.num_changes == min(costs)
        assert predict_one(tree, _apply(row, found.changes)) == found.target_label


def test_one_change_is_enough_when_value_unseen_at_node() -> None:
    # Ví dụ bốn dòng: đổi A thành c là đủ, vì nút hỏi B chưa gặp giá trị x.
    ds = load_csv("A,B,C,y\na,x,q,1\nc,y,q,1\nc,z,q,0\nb,z,q,1\n", "y", from_text=True)
    found = find_counterfactual(build_tree(ds), {"A": "a", "B": "x", "C": "q"})
    assert found is not None
    assert [(c.feature, c.new_value) for c in found.changes] == [("A", "c")]


def test_never_suggests_value_outside_known_domain() -> None:
    ds = load_csv("A,y\na,1\nb,1\n", "y", from_text=True)
    root = Node(
        class_counts={"0": 3, "1": 2},
        feature="A",
        kind="categorical",
        majority_label="0",
        children={k: Node(class_counts={"1": 1}, label="1") for k in ("a", "b")},
    )
    # Nhãn 0 chỉ đạt được bằng giá trị lạ, nên không được đề xuất.
    assert find_counterfactual(root, ds.rows[0]) is None
    found = find_counterfactual(root, ds.rows[0], domains={"A": ["a", "b", "c"]})
    assert found is not None and found.changes[0].new_value == "c"
