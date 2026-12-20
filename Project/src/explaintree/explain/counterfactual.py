"""Tìm phản thực tế tối tiểu theo số thuộc tính thay đổi (F5, T4)."""

from __future__ import annotations

from dataclasses import dataclass

from explaintree.data.loader import ValueType
from explaintree.tree.builder import predict_one
from explaintree.tree.node import Node


@dataclass(frozen=True)
class FeatureChange:
    """Một thay đổi đề xuất trên một thuộc tính."""

    feature: str
    old_value: ValueType
    new_value: str
    operator: str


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
        parts = [f"{c.feature} ({c.old_value} → {c.operator} {c.new_value})" for c in self.changes]
        return (
            f"Để đổi dự đoán từ '{self.original_label}' sang '{self.target_label}', "
            f"chỉ cần thay đổi {self.num_changes} thuộc tính: " + ", ".join(parts) + "."
        )


def _value_satisfies_branch(
    val: ValueType,
    kind: str | None,
    threshold: float | None,
    branch_key: str,
) -> bool:
    """Kiểm tra giá trị hiện tại của hồ sơ có đi theo nhánh branch_key không."""
    if kind == "numeric":
        if not isinstance(val, (int, float)) or threshold is None:
            return False
        if branch_key == "<=":
            return float(val) <= threshold
        return float(val) > threshold
    return str(val) == branch_key


def _search_leaves(
    node: Node,
    row: dict[str, ValueType],
    target_label: str | None,
    original_label: str,
    changed: dict[str, FeatureChange],
    best: list[CounterfactualResult],
) -> None:
    """Duyệt toàn bộ lá có nhãn mục tiêu để chọn tập thay đổi ít thuộc tính nhất (T4)."""
    if node.is_leaf():
        lbl = node.label or ""
        if lbl == original_label:
            return
        if target_label is not None and lbl != target_label:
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

    # Nhánh cận: nếu số thuộc tính đã đổi >= nghiệm tốt nhất thì bỏ qua.
    if best and len(changed) >= best[0].num_changes:
        return

    assert node.feature is not None
    feat = node.feature
    old_val = row.get(feat)

    for branch_key, child in node.children.items():
        if _value_satisfies_branch(old_val, node.kind, node.threshold, branch_key):
            _search_leaves(child, row, target_label, original_label, changed, best)
        else:
            already_changed = feat in changed
            if node.kind == "numeric":
                assert node.threshold is not None
                change = FeatureChange(
                    feature=feat,
                    old_value=old_val,
                    new_value=f"{node.threshold:g}",
                    operator=branch_key,
                )
            else:
                change = FeatureChange(
                    feature=feat,
                    old_value=old_val,
                    new_value=branch_key,
                    operator="=",
                )
            changed[feat] = change
            _search_leaves(child, row, target_label, original_label, changed, best)
            if not already_changed:
                del changed[feat]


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
    _search_leaves(root, row, target_label, original_label, {}, best)
    return best[0] if best else None
