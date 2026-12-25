"""Các độ đo lý thuyết thông tin: entropy, IG, SplitInfo, GR (F2, T1)."""

from __future__ import annotations

import math
from collections import Counter


def entropy_from_counts(counts: dict[str, int], total: int) -> float:
    """Tính H(D) = - sum p_c * log2(p_c), quy ước 0 * log2(0) = 0.

    Ví dụ: ``entropy_from_counts({'a': 2, 'b': 2}, 4)`` trả về ``1.0``.
    """
    if total <= 0:
        return 0.0
    entropy_val = 0.0
    for count in counts.values():
        if count > 0:
            prob = count / total
            entropy_val -= prob * math.log2(prob)
    return entropy_val


def entropy(labels: list[str]) -> float:
    """Tính H(D) = - sum p_c * log2(p_c) trên danh sách nhãn."""
    if not labels:
        return 0.0
    counts = Counter(labels)
    return entropy_from_counts(dict(counts), len(labels))


def _count_labels_by_value(
    feature_values: list[str], labels: list[str]
) -> dict[str, dict[str, int]]:
    """Đếm nhãn theo từng giá trị rời rạc của thuộc tính A.

    Entropy chỉ cần số đếm nên không phải chép lại danh sách nhãn của từng nhóm.
    Ví dụ: ``['x', 'x', 'y'], ['a', 'b', 'b']`` cho ``{'x': {'a': 1, 'b': 1}, 'y': {'b': 1}}``.
    """
    if len(feature_values) != len(labels):
        raise ValueError("Độ dài feature_values và labels phải bằng nhau.")
    groups: dict[str, dict[str, int]] = {}
    for (val, lbl), count in Counter(zip(feature_values, labels, strict=True)).items():
        groups.setdefault(val, {})[lbl] = count
    return groups


def information_gain(feature_values: list[str], labels: list[str]) -> float:
    """Tính độ lợi thông tin IG(D, A) = H(D) - sum (|D_v|/|D|) * H(D_v)."""
    if not labels:
        return 0.0
    groups = _count_labels_by_value(feature_values, labels)
    total = len(labels)
    parent_h = entropy(labels)
    branch_terms: list[float] = []
    for counts in groups.values():
        size = sum(counts.values())
        branch_terms.append((size / total) * entropy_from_counts(counts, size))
    weighted_h = sum(branch_terms)
    # Kẹp >= 0 để tránh sai số dấu phẩy động cỡ -1e-16 khi IG thực tế bằng 0.
    return max(0.0, parent_h - weighted_h)


def split_info(feature_values: list[str]) -> float:
    """Tính SplitInfo(D, A) = - sum (|D_v|/|D|) * log2(|D_v|/|D|)."""
    total = len(feature_values)
    if total == 0:
        return 0.0
    counts = Counter(feature_values)
    info = 0.0
    for count in counts.values():
        prob = count / total
        if prob > 0.0:
            info -= prob * math.log2(prob)
    return info


def gain_ratio(feature_values: list[str], labels: list[str]) -> float:
    """Tính tỷ số độ lợi GR(D, A) = IG(D, A) / SplitInfo(D, A)."""
    si = split_info(feature_values)
    if si <= 0.0:
        return 0.0
    return information_gain(feature_values, labels) / si
