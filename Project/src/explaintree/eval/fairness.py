"""Kiểm tra công bằng theo nhóm (hướng mở rộng bắt buộc ở mức khá)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroupFairnessReport:
    """Báo cáo tỷ lệ dự đoán dương tính giữa các nhóm nhạy cảm."""

    sensitive_feature: str
    positive_label: str
    group_counts: dict[str, int]
    positive_rates: dict[str, float]
    demographic_parity_diff: float


def group_fairness_audit(
    y_pred: list[str],
    sensitive_values: list[str],
    *,
    sensitive_feature: str,
    positive_label: str,
) -> GroupFairnessReport:
    """So sánh tỷ lệ dự đoán dương tính (P(ŷ = + | G = g)) giữa các nhóm g.

    Lưu ý: thuộc tính nhạy cảm chỉ dùng để kiểm toán sau khi dự đoán,
    không đưa vào quá trình huấn luyện cây.
    """
    if len(y_pred) != len(sensitive_values):
        raise ValueError("Độ dài y_pred và sensitive_values phải bằng nhau.")
    if not y_pred:
        return GroupFairnessReport(
            sensitive_feature=sensitive_feature,
            positive_label=positive_label,
            group_counts={},
            positive_rates={},
            demographic_parity_diff=0.0,
        )

    counts: dict[str, int] = {}
    pos_counts: dict[str, int] = {}
    for pred, group in zip(y_pred, sensitive_values, strict=True):
        counts[group] = counts.get(group, 0) + 1
        if pred == positive_label:
            pos_counts[group] = pos_counts.get(group, 0) + 1

    rates = {g: pos_counts.get(g, 0) / counts[g] for g in sorted(counts)}
    dp_diff = (max(rates.values()) - min(rates.values())) if len(rates) >= 2 else 0.0

    return GroupFairnessReport(
        sensitive_feature=sensitive_feature,
        positive_label=positive_label,
        group_counts=dict(sorted(counts.items())),
        positive_rates=rates,
        demographic_parity_diff=dp_diff,
    )
