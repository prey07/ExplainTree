"""Cấu trúc nút chuẩn của cây quyết định dùng chung toàn hệ thống (mục 4.2 AGENTS.md)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

NodeKind = Literal["categorical", "numeric"]


@dataclass
class Node:
    """Một nút trong hoặc nút lá của cây quyết định.

    - Lá: dùng ``label`` và ``class_counts``; ``feature`` là None.
    - Nút trong: dùng ``feature``, ``kind``, ``threshold`` (nếu numeric),
      ``children``, ``class_counts`` và ``majority_label`` (dùng khi cắt tỉa).
    """

    class_counts: dict[str, int]
    label: str | None = None
    feature: str | None = None
    kind: NodeKind | None = None
    threshold: float | None = None
    children: dict[str, Node] = field(default_factory=dict)
    majority_label: str | None = None

    def is_leaf(self) -> bool:
        """Trả về True nếu nút là lá."""
        return self.label is not None

    def count_nodes(self) -> int:
        """Đếm tổng số nút (cả nút trong và lá) của cây con gốc tại nút này."""
        if self.is_leaf():
            return 1
        return 1 + sum(child.count_nodes() for child in self.children.values())

    def count_leaves(self) -> int:
        """Đếm tổng số lá của cây con gốc tại nút này."""
        if self.is_leaf():
            return 1
        return sum(child.count_leaves() for child in self.children.values())

    def depth(self) -> int:
        """Độ sâu của cây con (lá có độ sâu 0)."""
        if self.is_leaf() or not self.children:
            return 0
        return 1 + max(child.depth() for child in self.children.values())

    def to_dict(self) -> dict[str, object]:
        """Chuyển cây thành dict thuần để trả về qua API hoặc lưu JSON."""
        if self.is_leaf():
            return {
                "is_leaf": True,
                "label": self.label,
                "class_counts": dict(self.class_counts),
            }
        return {
            "is_leaf": False,
            "feature": self.feature,
            "kind": self.kind,
            "threshold": self.threshold,
            "majority_label": self.majority_label,
            "class_counts": dict(self.class_counts),
            "children": {key: child.to_dict() for key, child in self.children.items()},
        }
