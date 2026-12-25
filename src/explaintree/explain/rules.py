"""Trích đường đi quyết định, quy tắc NẾU-THÌ và xuất toàn bộ cây (F4)."""

from __future__ import annotations

from dataclasses import dataclass

from explaintree.data.loader import ValueType
from explaintree.tree.node import Node


@dataclass(frozen=True)
class RuleCondition:
    """Một điều kiện đơn trong quy tắc quyết định."""

    feature: str
    operator: str
    value: str
    # Chỉ dùng với operator "not in": các giá trị nút đã gặp khi huấn luyện.
    excluded: tuple[str, ...] = ()

    def to_vietnamese(self) -> str:
        """Biểu diễn điều kiện thành chuỗi tiếng Việt dễ đọc."""
        if self.operator == "not in":
            return f"{self.feature} không thuộc {self.value}"
        return f"{self.feature} {self.operator} {self.value}"


@dataclass(frozen=True)
class DecisionRule:
    """Một quy tắc hoàn chỉnh dạng NẾU (điều kiện) THÌ (nhãn dự đoán)."""

    conditions: tuple[RuleCondition, ...]
    label: str
    class_counts: dict[str, int]
    # True: hồ sơ mang giá trị nút chưa gặp, nhãn là nhãn đa số của nút đó.
    is_default: bool = False

    def to_vietnamese(self) -> str:
        """Xuất quy tắc thành câu tiếng Việt 'NẾU ... THÌ ...'."""
        if not self.conditions:
            return f"MẶC ĐỊNH THÌ lớp = {self.label}"
        joined = " VÀ ".join(c.to_vietnamese() for c in self.conditions)
        return f"NẾU {joined} THÌ lớp = {self.label}"

    def matches(self, row: dict[str, ValueType]) -> bool:
        """Kiểm tra một hồ sơ có thỏa toàn bộ điều kiện của quy tắc không."""
        for cond in self.conditions:
            val = row.get(cond.feature)
            if cond.operator == "=":
                if str(val) != cond.value:
                    return False
            elif cond.operator == "not in":
                if str(val) in cond.excluded:
                    return False
            elif cond.operator in ("<=", ">"):
                if not isinstance(val, (int, float)):
                    return False
                thr = float(cond.value)
                if cond.operator == "<=" and not (float(val) <= thr):
                    return False
                if cond.operator == ">" and not (float(val) > thr):
                    return False
            else:
                return False
        return True


@dataclass(frozen=True)
class PredictionExplanation:
    """Giải thích chi tiết cho một dự đoán đơn lẻ."""

    label: str
    path: list[RuleCondition]
    rule_text: str
    fallback_used: bool = False


def _unseen_condition(node: Node) -> RuleCondition:
    """Điều kiện "giá trị khác mọi nhánh" của một nút rời rạc.

    Ví dụ: nút hỏi ``mau`` có nhánh ``do``, ``xanh`` cho ``mau không thuộc {do, xanh}``.
    """
    assert node.feature is not None
    seen = tuple(sorted(node.children))
    text = "{" + ", ".join(seen) + "}"
    return RuleCondition(feature=node.feature, operator="not in", value=text, excluded=seen)


def extract_rules(root: Node) -> list[DecisionRule]:
    """Xuất cây thành tập quy tắc: mỗi lá một quy tắc, mỗi nút rời rạc thêm một quy tắc mặc định.

    Quy tắc mặc định mô tả đúng việc ``predict_one`` trả nhãn đa số khi gặp giá trị lạ.
    Nhờ vậy mỗi hồ sơ đủ giá trị thỏa đúng một quy tắc.
    """
    rules: list[DecisionRule] = []
    _collect_rules(root, [], rules)
    return rules


def _collect_rules(
    node: Node,
    prefix: list[RuleCondition],
    rules: list[DecisionRule],
) -> None:
    """Duyệt DFS từ gốc xuống từng lá để thu thập quy tắc NẾU-THÌ."""
    if node.is_leaf():
        rules.append(
            DecisionRule(
                conditions=tuple(prefix),
                label=node.label or "",
                class_counts=dict(node.class_counts),
            )
        )
        return

    assert node.feature is not None
    if node.kind == "numeric":
        assert node.threshold is not None
        thr_str = repr(node.threshold)
        for branch_key in ("<=", ">"):
            if branch_key in node.children:
                cond = RuleCondition(feature=node.feature, operator=branch_key, value=thr_str)
                prefix.append(cond)
                _collect_rules(node.children[branch_key], prefix, rules)
                prefix.pop()
    else:
        for val_key in sorted(node.children):
            cond = RuleCondition(feature=node.feature, operator="=", value=val_key)
            prefix.append(cond)
            _collect_rules(node.children[val_key], prefix, rules)
            prefix.pop()
        rules.append(
            DecisionRule(
                conditions=(*prefix, _unseen_condition(node)),
                label=node.majority_label or "",
                class_counts=dict(node.class_counts),
                is_default=True,
            )
        )


def explain_prediction(root: Node, row: dict[str, ValueType]) -> PredictionExplanation:
    """Giải thích đường đi quyết định và quy tắc NẾU-THÌ cho một hồ sơ."""
    path: list[RuleCondition] = []
    node = root
    fallback_used = False

    while not node.is_leaf():
        feat = node.feature
        assert feat is not None
        val = row.get(feat)
        if node.kind == "numeric":
            assert node.threshold is not None
            if not isinstance(val, (int, float)):
                fallback_used = True
                break
            op = "<=" if float(val) <= node.threshold else ">"
            path.append(
                RuleCondition(feature=feat, operator=op, value=repr(node.threshold))
            )
            node = node.children[op]
        else:
            key = str(val)
            if key not in node.children:
                path.append(_unseen_condition(node))
                fallback_used = True
                break
            path.append(RuleCondition(feature=feat, operator="=", value=key))
            node = node.children[key]

    label = (node.majority_label if fallback_used else node.label) or ""
    rule = DecisionRule(conditions=tuple(path), label=label, class_counts=dict(node.class_counts))
    return PredictionExplanation(
        label=label,
        path=path,
        rule_text=rule.to_vietnamese(),
        fallback_used=fallback_used,
    )


def predict_with_rules(rules: list[DecisionRule], row: dict[str, ValueType]) -> str | None:
    """Dự đoán bằng tập quy tắc trích ra từ cây (dùng để kiểm thử tương đương)."""
    for rule in rules:
        if rule.matches(row):
            return rule.label
    return None
