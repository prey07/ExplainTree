"""Kiểm tra công bằng theo nhóm kèm khoảng tin cậy Wilson 95% (MR)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

_Z_95 = 1.959963984540054


@dataclass(frozen=True)
class GroupFairnessReport:
    """Báo cáo tỷ lệ dự đoán dương tính và khoảng tin cậy Wilson 95% giữa các nhóm."""

    sensitive_feature: str
    positive_label: str
    group_counts: dict[str, int]
    positive_rates: dict[str, float]
    demographic_parity_diff: float
    wilson_ci: dict[str, tuple[float, float]] = field(default_factory=dict)
    sufficient_sample: dict[str, bool] = field(default_factory=dict)
    min_group_size: int = 30


def _wilson_interval(successes: int, total: int, z: float = _Z_95) -> tuple[float, float]:
    """Tính khoảng tin cậy Wilson 95% cho tỷ lệ nhị phân."""
    if total <= 0:
        return 0.0, 0.0
    p_hat = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p_hat + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * total)) / total)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def group_fairness_audit(
    y_pred: list[str],
    sensitive_values: list[str],
    *,
    sensitive_feature: str,
    positive_label: str,
    min_group_size: int = 30,
) -> GroupFairnessReport:
    """So sánh tỷ lệ dự đoán dương tính (P(ŷ = + | G = g)) trên các nhóm đủ cỡ mẫu.

    Các nhóm có cỡ mẫu < ``min_group_size`` được đánh dấu ``sufficient_sample[g] = False``
    và không đưa vào phép tính ``demographic_parity_diff``.
    """
    if len(y_pred) != len(sensitive_values):
        raise ValueError("Độ dài y_true/y_pred và sensitive_values phải bằng nhau.")
    if min_group_size < 1:
        raise ValueError("Tham số min_group_size phải lớn hơn hoặc bằng 1.")
    if not y_pred:
        return GroupFairnessReport(
            sensitive_feature=sensitive_feature,
            positive_label=positive_label,
            group_counts={},
            positive_rates={},
            demographic_parity_diff=0.0,
            wilson_ci={},
            sufficient_sample={},
            min_group_size=min_group_size,
        )

    counts: dict[str, int] = {}
    pos_counts: dict[str, int] = {}
    for pred, group in zip(y_pred, sensitive_values, strict=True):
        counts[group] = counts.get(group, 0) + 1
        if pred == positive_label:
            pos_counts[group] = pos_counts.get(group, 0) + 1

    rates: dict[str, float] = {}
    wilson: dict[str, tuple[float, float]] = {}
    sufficient: dict[str, bool] = {}
    for grp in sorted(counts):
        n = counts[grp]
        k = pos_counts.get(grp, 0)
        rates[grp] = k / n
        wilson[grp] = _wilson_interval(k, n)
        sufficient[grp] = n >= min_group_size

    eligible_rates = [rates[g] for g in rates if sufficient[g]]
    dp_diff = (max(eligible_rates) - min(eligible_rates)) if len(eligible_rates) >= 2 else 0.0

    return GroupFairnessReport(
        sensitive_feature=sensitive_feature,
        positive_label=positive_label,
        group_counts=dict(sorted(counts.items())),
        positive_rates=rates,
        demographic_parity_diff=dp_diff,
        wilson_ci=wilson,
        sufficient_sample=sufficient,
        min_group_size=min_group_size,
    )
