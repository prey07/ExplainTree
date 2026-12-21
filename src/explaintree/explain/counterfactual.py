"""Tìm phản thực tế tối tiểu theo số thuộc tính thay đổi (F5, T4)."""

from __future__ import annotations

from dataclasses import dataclass

from explaintree.data.loader import ValueType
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
        """Diễn giải phản thực tế thành câu tiếng Việt dễ hiểu."""
        if not self.changes:
            return "Không cần thay đổi thuộc tính nào."
        parts: list[str] = []
        for c in self.changes:
            if c.lower_bound is not None and c.upper_bound is not None:
                lo = repr(c.lower_bound)
                hi = repr(c.upper_bound)
                parts.append(f"{c.feature} ({c.old_value} → {lo} < {c.feature} <= {hi})")
            else:
                parts.append(f"{c.feature} ({c.old_value} → {c.operator} {c.new_value})")
        return (
            f"Để đổi dự đoán từ '{self.original_label}' sang '{self.target_label}', "
            f"chỉ cần thay đổi {self.num_changes} thuộc tính: " + ", ".join(parts) + "."
        )


def _in_interval(val: ValueType, lower: float | None, upper: float | None) -> bool:
    """Kiểm tra giá trị hiện tại có nằm trong khoảng (lower, upper] không."""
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
    """Tạo FeatureChange mô tả đầy đủ cận dưới/trên cho thuộc tính số."""
    if lower is not None and upper is not None:
        lo = repr(lower)
        hi = repr(upper)
        return FeatureChange(
            feature=feature,
            old_value=old_val,
            new_value=f"({lo}, {hi}]",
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


def _step_numeric(
    node: Node,
    branch_key: str,
    row: dict[str, ValueType],
    intervals: dict[str, tuple[float | None, float | None]],
    changed: dict[str, FeatureChange],
) -> tuple[bool, tuple[float | None, float | None] | None, FeatureChange | None, bool]:
    """Cập nhật khoảng (lower, upper] cho thuộc tính số và kiểm tra tính khả thi."""
    assert node.feature is not None and node.threshold is not None
    feat = node.feature
    old_iv = intervals.get(feat)
    lo, hi = old_iv if old_iv is not None else (None, None)

    if branch_key == "<=":
        hi = node.threshold if hi is None else min(hi, node.threshold)
    else:
        lo = node.threshold if lo is None else max(lo, node.threshold)

    if lo is not None and hi is not None and lo >= hi:
        return False, None, None, False

    intervals[feat] = (lo, hi)
    prev_change = changed.get(feat)
    had_change = feat in changed

    if _in_interval(row.get(feat), lo, hi):
        changed.pop(feat, None)
    else:
        changed[feat] = _make_numeric_change(feat, row.get(feat), lo, hi)
    return True, old_iv, prev_change, had_change


def _search_leaves(
    node: Node,
    row: dict[str, ValueType],
    target_label: str | None,
    original_label: str,
    intervals: dict[str, tuple[float | None, float | None]],
    changed: dict[str, FeatureChange],
    best: list[CounterfactualResult],
) -> None:
    """Duyệt toàn bộ lá có nhãn mục tiêu để chọn tập thay đổi ít thuộc tính nhất (T4)."""
    if node.is_leaf():
        lbl = node.label or ""
        if lbl == original_label or (target_label is not None and lbl != target_label):
            return
        candidate = CounterfactualResult(
            original_label=original_label,
            target_label=lbl,
            changes=list(changed.values()),
            num_changes=len(changed),
        )
        if not best or candidate.num_changes < best[0].num_changes:
            best.clear()
            best.append(candidate)
        return

    if best and len(changed) >= best[0].num_changes:
        return

    assert node.feature is not None
    feat = node.feature
    old_val = row.get(feat)

    for branch_key, child in node.children.items():
        if node.kind == "numeric":
            feasible, old_iv, prev_ch, had_ch = _step_numeric(
                node, branch_key, row, intervals, changed
            )
            if not feasible:
                continue
            _search_leaves(child, row, target_label, original_label, intervals, changed, best)
            if old_iv is None:
                intervals.pop(feat, None)
            else:
                intervals[feat] = old_iv
            if had_ch and prev_ch is not None:
                changed[feat] = prev_ch
            else:
                changed.pop(feat, None)
        else:
            if str(old_val) == branch_key:
                _search_leaves(child, row, target_label, original_label, intervals, changed, best)
            else:
                prev_ch = changed.get(feat)
                had_ch = feat in changed
                changed[feat] = FeatureChange(
                    feature=feat, old_value=old_val, new_value=branch_key, operator="="
                )
                _search_leaves(child, row, target_label, original_label, intervals, changed, best)
                if had_ch and prev_ch is not None:
                    changed[feat] = prev_ch
                else:
                    changed.pop(feat, None)


def find_counterfactual(
    root: Node,
    row: dict[str, ValueType],
    target_label: str | None = None,
) -> CounterfactualResult | None:
    """Tìm phản thực tế thay đổi ít thuộc tính nhất để đổi kết quả dự đoán.

    Trả về ``None`` nếu cây chỉ có một nhãn hoặc không tồn tại lá mang ``target_label``.
    """
    original_label = predict_one(root, row)
    if target_label is not None and target_label == original_label:
        return CounterfactualResult(
            original_label=original_label,
            target_label=target_label,
            changes=[],
            num_changes=0,
        )

    best: list[CounterfactualResult] = []
    _search_leaves(root, row, target_label, original_label, {}, {}, best)
    return best[0] if best else None
