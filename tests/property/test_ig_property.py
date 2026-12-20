"""Kiểm thử thuộc tính (Hypothesis) cho bất biến T1: IG(D, A) >= 0."""

from __future__ import annotations

import math

from hypothesis import given
from hypothesis import strategies as st

from explaintree.tree.metrics import information_gain


@given(
    pairs=st.lists(
        st.tuples(st.sampled_from(["x", "y", "z"]), st.sampled_from(["0", "1", "2"])),
        min_size=1,
        max_size=40,
    )
)
def test_information_gain_non_negative(pairs: list[tuple[str, str]]) -> None:
    features = [p[0] for p in pairs]
    labels = [p[1] for p in pairs]
    ig = information_gain(features, labels)
    assert ig >= 0.0


@given(
    values=st.lists(st.sampled_from(["a", "b", "c"]), min_size=1, max_size=4, unique=True),
    label_pattern=st.lists(st.sampled_from(["0", "1"]), min_size=1, max_size=5),
)
def test_information_gain_zero_when_independent(
    values: list[str],
    label_pattern: list[str],
) -> None:
    # Mọi nhánh v đều có cùng phân phối nhãn label_pattern -> A độc lập với nhãn.
    features: list[str] = []
    labels: list[str] = []
    for v in values:
        for lbl in label_pattern:
            features.append(v)
            labels.append(lbl)
    # So sánh có sai số dấu phẩy động vì 1/3 + 1/3 + 1/3 có thể lệch cỡ 1e-16.
    assert math.isclose(information_gain(features, labels), 0.0, abs_tol=1e-12)
