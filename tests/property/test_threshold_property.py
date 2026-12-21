"""Kiểm thử thuộc tính (Hypothesis) cho bất biến chọn ngưỡng T2."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from explaintree.data.threshold import best_numeric_threshold, find_candidate_thresholds


@given(
    pairs=st.lists(
        st.tuples(
            st.floats(min_value=-1e4, max_value=1e4, width=32, allow_nan=False, allow_infinity=False),
            st.sampled_from(["0", "1", "2"]),
        ),
        min_size=2,
        max_size=30,
    )
)
def test_candidates_only_at_label_boundaries(pairs: list[tuple[float, str]]) -> None:
    values = [p[0] for p in pairs]
    labels = [p[1] for p in pairs]

    candidates = find_candidate_thresholds(values, labels)
    # Mỗi ngưỡng ứng viên phải nằm chặt giữa hai giá trị phân biệt có nhãn khác nhau ở hai phía
    for t in candidates:
        left_labels = {lbl for v, lbl in pairs if v < t}
        right_labels = {lbl for v, lbl in pairs if v > t}
        assert left_labels and right_labels
        assert len(left_labels | right_labels) >= 2


@given(
    pairs=st.lists(
        st.tuples(
            st.integers(min_value=-50, max_value=50).map(float),
            st.sampled_from(["A", "B"]),
        ),
        min_size=2,
        max_size=25,
    ),
    min_leaf=st.integers(min_value=1, max_value=4),
)
def test_best_threshold_score_non_negative(
    pairs: list[tuple[float, str]], min_leaf: int
) -> None:
    values = [p[0] for p in pairs]
    labels = [p[1] for p in pairs]
    res = best_numeric_threshold(values, labels, criterion="id3", min_samples_leaf=min_leaf)
    if res is not None:
        assert res.score >= 0.0
        left_n = sum(1 for v in values if v <= res.threshold)
        assert left_n >= min_leaf
        assert len(values) - left_n >= min_leaf
