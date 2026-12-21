"""Tìm phản thực tế tối tiểu bằng cách duyệt tập quy tắc trích từ cây (F5, T4)."""

from __future__ import annotations

from dataclasses import dataclass

from explaintree.data.loader import ValueType
from explaintree.explain.rules import DecisionRule, extract_rules
from explaintree.tree.builder import predict_one
from explaintree.tree.node import Node


@dataclass(frozen=True)
class FeatureChange:
    """Một thay đổi đề xuất trên một thuộc tính (rời rạc hoặc khoảng số)."""

    feature: str
    old_value: ValueType
    new_value: str
    operator: str
    lower_bound: float | None = None
    upper_bound: float | None = None


@dataclass(frozen=True)
class CounterfactualResult:
    """Kết quả tìm phản thực tế tối tiểu cho một hồ sơ."""

    original_label: str
    target_label: str
    changes: list[FeatureChange]
    num_changes: int

    def to_vietnamese(self) -> str:
        """Diễn giải phản thực tế thành câu tiếng Việt dễ hiểu.

        Ví dụ: với 1 thay đổi ``x (2.0 -> 5 < x <= 7)``, trả về câu mô tả đổi nhãn.
        """
        if not self.changes:
            return "Không cần thay đổi thuộc tính nào."
        parts: list[str] = []
        for change in self.changes:
            if change.lower_bound is not None and change.upper_bound is not None:
                lo_text = repr(change.lower_bound)
                hi_text = repr(change.upper_bound)
                parts.append(
                    f"{change.feature} ({change.old_value} → {lo_text} < {change.feature} <= {hi_text})"
                )
            else:
                parts.append(
                    f"{change.feature} ({change.old_value} → {change.operator} {change.new_value})"
                )
        return (
            f"Để đổi dự đoán từ '{self.original_label}' sang '{self.target_label}', "
            f"chỉ cần thay đổi {self.num_changes} thuộc tính: " + ", ".join(parts) + "."
        )


def _in_interval(val: ValueType, lower: float | None, upper: float | None) -> bool:
    """Kiểm tra giá trị số có nằm trong khoảng (lower, upper] không.

    Ví dụ: ``_in_interval(6.0, 5.0, 7.0)`` trả về ``True``; ``_in_interval(5.0, 5.0, 7.0)`` trả về ``False``.
    """
    if not isinstance(val, (int, float)):
        return False
    num = float(val)
    if lower is not None and not (num > lower):
        return False
    return upper is None or num <= upper


def _make_numeric_change(
    feature: str,
    old_val: ValueType,
    lower: float | None,
    upper: float | None,
) -> FeatureChange:
    """Tạo FeatureChange mô tả đầy đủ cận dưới/trên cho thuộc tính số.

    Ví dụ: ``(5.0, 7.0]`` tạo ``FeatureChange(..., new_value='(5.0, 7.0]', operator='in')``.
    """
    if lower is not None and upper is not None:
        lo_text = repr(lower)
        hi_text = repr(upper)
        return FeatureChange(
            feature=feature,
            old_value=old_val,
            new_value=f"({lo_text}, {hi_text}]",
            operator="in",
            lower_bound=lower,
            upper_bound=upper,
        )
    if lower is not None:
        return FeatureChange(
            feature=feature,
            old_value=old_val,
            new_value=repr(lower),
            operator=">",
            lower_bound=lower,
        )
    assert upper is not None
    return FeatureChange(
        feature=feature,
        old_value=old_val,
        new_value=repr(upper),
        operator="<=",
        upper_bound=upper,
    )


def _collect_rule_constraints(
    rule: DecisionRule,
) -> tuple[list[str], dict[str, str], dict[str, list[float | None]]]:
    """Gom các điều kiện của quy tắc theo tên thuộc tính giữ nguyên thứ tự xuất hiện.

    Ví dụ: ``x > 5 VÀ x <= 7`` cho ``(['x'], {}, {'x': [5.0, 7.0]})``.
    """
    cat_targets: dict[str, str] = {}
    num_bounds: dict[str, list[float | None]] = {}
    feature_order: list[str] = []

    for cond in rule.conditions:
        if cond.feature not in cat_targets and cond.feature not in num_bounds:
            feature_order.append(cond.feature)
        if cond.operator == "=":
            cat_targets[cond.feature] = cond.value
        else:
            thr = float(cond.value)
            bounds = num_bounds.setdefault(cond.feature, [None, None])
            if cond.operator == "<=":
                bounds[1] = thr if bounds[1] is None else min(bounds[1], thr)
            else:
                bounds[0] = thr if bounds[0] is None else max(bounds[0], thr)
    return feature_order, cat_targets, num_bounds


def _changes_for_rule(rule: DecisionRule, row: dict[str, ValueType]) -> list[FeatureChange] | None:
    """Tính danh sách thuộc tính cần đổi để hồ sơ thỏa ``rule``; trả None nếu không khả thi.

    Ví dụ: quy tắc ``x > 5 VÀ x <= 7`` với ``row={'x': 2.0}`` trả về 1 thay đổi ``(5.0, 7.0]``.
    """
    feature_order, cat_targets, num_bounds = _collect_rule_constraints(rule)
    changes: list[FeatureChange] = []
    for feat in feature_order:
        old_val = row.get(feat)
        if feat in cat_targets:
            target_val = cat_targets[feat]
            if str(old_val) != target_val:
                changes.append(
                    FeatureChange(
                        feature=feat,
                        old_value=old_val,
                        new_value=target_val,
                        operator="=",
                    )
                )
        else:
            lo, hi = num_bounds[feat]
            if lo is not None and hi is not None and lo >= hi:
                return None
            if not _in_interval(old_val, lo, hi):
                changes.append(_make_numeric_change(feat, old_val, lo, hi))
    return changes


def find_counterfactual(
    root: Node,
    row: dict[str, ValueType],
    target_label: str | None = None,
) -> CounterfactualResult | None:
    """Tìm phản thực tế thay đổi ít thuộc tính nhất bằng cách duyệt tập quy tắc từ cây.

    Ví dụ: với cây ``x <= 5 -> A; x > 5 -> B`` và ``row={'x': 2.0}``, trả về ``num_changes=1``.
    """
    original_label = predict_one(root, row)
    if target_label is not None and target_label == original_label:
        return CounterfactualResult(
            original_label=original_label,
            target_label=target_label,
            changes=[],
            num_changes=0,
        )

    best: CounterfactualResult | None = None
    for rule in extract_rules(root):
        if rule.label == original_label:
            continue
        if target_label is not None and rule.label != target_label:
            continue
        changes = _changes_for_rule(rule, row)
        if changes is None:
            continue
        if best is None or len(changes) < best.num_changes:
            best = CounterfactualResult(
                original_label=original_label,
                target_label=rule.label,
                changes=changes,
                num_changes=len(changes),
            )
    return best
