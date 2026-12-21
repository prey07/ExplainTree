"""Chọn ngưỡng nhị phân tối ưu cho thuộc tính liên tục (F1, T2)."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class ThresholdResult:
    """Kết quả chọn ngưỡng cho một thuộc tính liên tục."""

    threshold: float
    score: float
    criterion: Literal["id3", "c45"]


@dataclass(frozen=True)
class _ValueGroup:
    """Nhóm các mẫu có cùng một giá trị số và bộ đếm nhãn tương ứng."""

    value: float
    counts: Counter[str]


def entropy_from_counts(counts: dict[str, int], total: int) -> float:
    """Tính H(D) = - sum p_c * log2(p_c), quy ước 0 * log2(0) = 0.

    Ví dụ: ``entropy_from_counts({'a': 2, 'b': 2}, 4)`` trả về ``1.0``.
    """
    if total <= 0:
        return 0.0
    entropy = 0.0
    for count in counts.values():
        if count > 0:
            prob = count / total
            entropy -= prob * math.log2(prob)
    return entropy


def _first_value(pair: tuple[float, str]) -> float:
    """Lấy giá trị số đầu tiên trong cặp (value, label) để sắp xếp.

    Ví dụ: ``_first_value((5.0, 'Co'))`` trả về ``5.0``.
    """
    return pair[0]


def _group_by_distinct_value(values: list[float], labels: list[str]) -> list[_ValueGroup]:
    """Sắp xếp O(n log n) và gom bộ đếm nhãn theo từng giá trị phân biệt.

    Ví dụ: ``values=[5.0, 5.0, 7.0], labels=['a', 'b', 'b']`` cho 2 nhóm ``5.0`` và ``7.0``.
    """
    pairs: list[tuple[float, str]] = []
    for val, lbl in zip(values, labels, strict=True):
        pairs.append((val, lbl))
    pairs.sort(key=_first_value)

    groups: list[_ValueGroup] = []
    for val, label in pairs:
        if not groups or groups[-1].value != val:
            groups.append(_ValueGroup(value=val, counts=Counter({label: 1})))
        else:
            groups[-1].counts[label] += 1
    return groups


def _has_label_boundary(left_labels: Counter[str], right_labels: Counter[str]) -> bool:
    """Kiểm tra hai nhóm giá trị liền kề có ít nhất một cặp nhãn khác nhau không.

    Ví dụ: ``Counter({'a': 1})`` và ``Counter({'b': 1})`` trả về ``True``.
    """
    if len(left_labels) > 1 or len(right_labels) > 1:
        return True
    return next(iter(left_labels)) != next(iter(right_labels))


def find_candidate_thresholds(values: list[float], labels: list[str]) -> list[float]:
    """Tìm các ngưỡng ứng viên tại điểm giữa hai giá trị liền kề có nhãn khác nhau (T2).

    Ví dụ: ``values=[5.0, 7.0, 10.0], labels=['Khong', 'Khong', 'Co']`` trả về ``[8.5]``.
    """
    if len(values) != len(labels):
        raise ValueError("Độ dài values và labels phải bằng nhau.")
    if len(values) < 2:
        return []

    groups = _group_by_distinct_value(values, labels)
    candidates: list[float] = []
    for idx in range(len(groups) - 1):
        left_grp = groups[idx]
        right_grp = groups[idx + 1]
        if _has_label_boundary(left_grp.counts, right_grp.counts):
            candidates.append((left_grp.value + right_grp.value) / 2.0)
    return candidates


def _split_ig_and_gr(
    parent_entropy: float,
    left_counts: dict[str, int],
    left_total: int,
    right_counts: dict[str, int],
    right_total: int,
) -> tuple[float, float | None]:
    """Tính cặp (IG, GR) cho một phép chia nhị phân.

    Ví dụ: chia đều 4 mẫu (2 'a', 2 'b') thành 2 nhánh thuần cho ``IG = 1.0, GR = 1.0``.
    """
    total = left_total + right_total
    weighted_h = (left_total / total) * entropy_from_counts(left_counts, left_total) + (
        right_total / total
    ) * entropy_from_counts(right_counts, right_total)
    ig = max(0.0, parent_entropy - weighted_h)

    p_left = left_total / total
    p_right = right_total / total
    split_info = -(p_left * math.log2(p_left) + p_right * math.log2(p_right))
    gr = (ig / split_info) if split_info > 0.0 else None
    return ig, gr


def best_numeric_threshold(
    values: list[float],
    labels: list[str],
    criterion: Literal["id3", "c45"] = "id3",
    min_samples_leaf: int = 1,
) -> ThresholdResult | None:
    """Chọn ngưỡng tối ưu theo IG (T2) trong O(n log n), trả điểm IG hoặc GR tại ngưỡng đó.

    Ví dụ: ``values=[5.0, 7.0, 10.0], labels=['Khong', 'Khong', 'Co']`` trả về ``threshold=8.5``.
    """
    if len(values) != len(labels):
        raise ValueError("Độ dài values và labels phải bằng nhau.")
    if min_samples_leaf < 1:
        raise ValueError("Tham số min_samples_leaf phải lớn hơn hoặc bằng 1.")
    if len(values) < 2 * min_samples_leaf:
        return None

    groups = _group_by_distinct_value(values, labels)
    if len(groups) < 2:
        return None

    total = len(values)
    right_counts: Counter[str] = Counter(labels)
    parent_entropy = entropy_from_counts(dict(right_counts), total)
    left_counts: Counter[str] = Counter()
    left_total = 0

    best_ig = -1.0
    best_result: ThresholdResult | None = None
    for idx in range(len(groups) - 1):
        left_grp = groups[idx]
        right_grp = groups[idx + 1]
        for label, cnt in left_grp.counts.items():
            left_counts[label] += cnt
            right_counts[label] -= cnt
            left_total += cnt

        right_total = total - left_total
        if left_total < min_samples_leaf or right_total < min_samples_leaf:
            continue
        if min_samples_leaf == 1 and not _has_label_boundary(left_grp.counts, right_grp.counts):
            continue

        ig, gr = _split_ig_and_gr(
            parent_entropy, dict(left_counts), left_total, dict(right_counts), right_total
        )
        score = ig if criterion == "id3" else gr
        if score is None:
            continue

        if ig > best_ig:
            best_ig = ig
            threshold = (left_grp.value + right_grp.value) / 2.0
            best_result = ThresholdResult(threshold=threshold, score=score, criterion=criterion)

    return best_result
