"""Kiểm thử đối chứng vét cạn cho thuật toán chọn ngưỡng (T2)."""

from __future__ import annotations

import math
import random

import pytest

from explaintree.data.threshold import best_numeric_threshold
from explaintree.tree.metrics import entropy_from_counts


def _bruteforce_best_threshold(
    values: list[float],
    labels: list[str],
    criterion: str,
    min_samples_leaf: int = 1,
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
    best_ig = -1.0
    best_score = -1.0
    found = False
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
        if left_n < min_samples_leaf or right_n < min_samples_leaf:
            continue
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
        # Theo T2: chọn ngưỡng tối ưu theo IG, sau đó báo điểm IG (id3) hoặc GR (c45).
        if not found or ig > best_ig:
            found = True
            best_ig = ig
            best_score = score
            best_t = t
    return (best_t, best_score) if found else None


@pytest.mark.parametrize("criterion", ["id3", "c45"])
@pytest.mark.parametrize("min_leaf", [1, 2, 3])
def test_threshold_matches_bruteforce(criterion: str, min_leaf: int) -> None:
    rng = random.Random(2026)
    for _ in range(25):
        n = rng.randint(4, 18)
        values = [float(rng.randint(0, 10)) for _ in range(n)]
        labels = [rng.choice(["A", "B", "C"]) for _ in range(n)]

        bf = _bruteforce_best_threshold(values, labels, criterion, min_samples_leaf=min_leaf)
        fast = best_numeric_threshold(
            values, labels, criterion=criterion, min_samples_leaf=min_leaf  # type: ignore[arg-type]
        )

        if bf is None:
            assert fast is None
        else:
            assert fast is not None
            assert fast.score == pytest.approx(bf[1], abs=1e-9)


def test_threshold_min_samples_leaf_gt_one_non_boundary_case() -> None:
    # Giá trị 1, 2, 3 đều nhãn 'a'; giá trị 4 nhãn 'b'; giá trị 5 nhãn 'a'.
    # Với min_samples_leaf=2: ngưỡng 1.5 bị loại (< 2 mẫu trái),
    # ngưỡng 3.5 bị loại (chỉ có 2 mẫu phải nhưng 4='b', 5='a'),
    # còn ngưỡng 2.5 (nằm giữa hai mẫu cùng nhãn 'a') là hợp lệ và tối ưu.
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    labels = ["a", "a", "a", "b", "a"]
    bf = _bruteforce_best_threshold(values, labels, "id3", min_samples_leaf=2)
    fast = best_numeric_threshold(values, labels, criterion="id3", min_samples_leaf=2)
    assert bf is not None and fast is not None
    assert fast.score == pytest.approx(bf[1], abs=1e-9)
    assert fast.threshold == pytest.approx(bf[0])
