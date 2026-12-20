"""Module đánh giá, kiểm chứng chéo và kiểm tra công bằng (N1, MR)."""

from explaintree.eval.fairness import GroupFairnessReport, group_fairness_audit
from explaintree.eval.metrics import (
    CrossValidationResult,
    EvaluationMetrics,
    compute_metrics,
    k_fold_cross_validate,
)

__all__ = [
    "CrossValidationResult",
    "EvaluationMetrics",
    "GroupFairnessReport",
    "compute_metrics",
    "group_fairness_audit",
    "k_fold_cross_validate",
]
