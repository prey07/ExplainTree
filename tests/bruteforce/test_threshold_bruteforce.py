"""Kiểm thử đối chứng vét cạn cho thuật toán chọn ngưỡng (T2)."""

from __future__ import annotations

import math
import random

import pytest

from explaintree.data.threshold import best_numeric_threshold, entropy_from_counts


def _bruteforce_best_threshold(
    values: list[float],
    labels: list[str],
    criterion: str,
) -> tuple[float, float] | None:
    """Thử mọi điểm giữa hai giá trị phân biệt liên tiếp để đối chứng."""
    distinct = sorted(set(values))
    if len(distinct) < 2:
        return None

    total = len(values)
    parent_counts: dict[str, int] = {}
    for lbl in labels:
        parent_counts[lbl] = parent_counts.get(lbl, 0) + 1
    parent_h = entropy_from_counts(parent_counts, total)

    best_t = 0.0
    best_score = -1.0
    for i in range(len(distinct) - 1):
        t = (distinct[i] + distinct[i + 1]) / 2.0
        left_counts: dict[str, int] = {}
        right_counts: dict[str, int] = {}
        left_n = 0
        for v, lbl in zip(values, labels, strict=True):
            if v <= t:
                left_counts[lbl] = left_counts.get(lbl, 0) + 1
                left_n += 1
            else:
                right_counts[lbl] = right_counts.get(lbl, 0) + 1
        right_n = total - left_n
        wh = (left_n / total) * entropy_from_counts(left_counts, left_n) + (
            right_n / total
        ) * entropy_from_counts(right_counts, right_n)
        ig = max(0.0, parent_h - wh)
        if criterion == "id3":
            score = ig
        else:
            p_l = left_n / total
            p_r = right_n / total
            si = -(p_l * math.log2(p_l) + p_r * math.log2(p_r))
            score = ig / si if si > 0 else 0.0
        if score > best_score:
            best_score = score
            best_t = t
    return best_t, best_score


@pytest.mark.parametrize("criterion", ["id3", "c45"])
def test_threshold_matches_bruteforce(criterion: str) -> None:
    rng = random.Random(2026)
    for _ in range(30):
        n = rng.randint(4, 18)
        values = [float(rng.randint(0, 10)) for _ in range(n)]
        labels = [rng.choice(["A", "B", "C"]) for _ in range(n)]

        bf = _bruteforce_best_threshold(values, labels, criterion)
        fast = best_numeric_threshold(values, labels, criterion=criterion)  # type: ignore[arg-type]

        if bf is None:
            assert fast is None
        else:
            assert fast is not None
            assert fast.score == pytest.approx(bf[1], abs=1e-9)
