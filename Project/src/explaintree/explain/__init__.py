"""Module giải thích quy tắc và phân tích phản thực tế (F4, F5)."""

from explaintree.explain.counterfactual import (
    CounterfactualResult,
    FeatureChange,
    find_counterfactual,
)
from explaintree.explain.rules import (
    DecisionRule,
    PredictionExplanation,
    RuleCondition,
    explain_prediction,
    extract_rules,
    predict_with_rules,
)

__all__ = [
    "CounterfactualResult",
    "DecisionRule",
    "FeatureChange",
    "PredictionExplanation",
    "RuleCondition",
    "explain_prediction",
    "extract_rules",
    "find_counterfactual",
    "predict_with_rules",
]
