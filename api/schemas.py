"""Mô hình request/response cho API ExplainTree."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class BuildTreeRequest(BaseModel):
    dataset_id: str
    target_column: str
    criterion: Literal["id3", "c45"] = "id3"
    max_depth: int | None = Field(default=None, ge=0)
    min_samples_leaf: int = Field(default=1, ge=1)
    val_ratio: float = Field(default=0.2, gt=0.0, lt=1.0)
    test_ratio: float = Field(default=0.2, gt=0.0, lt=1.0)
    seed: int = 42
    excluded_features: list[str] = Field(default_factory=list)
    # Kiểu cột người dùng tự chọn; cột không nêu thì hệ thống tự nhận.
    column_types: dict[str, Literal["categorical", "numeric"]] = Field(default_factory=dict)


class PredictRequest(BaseModel):
    row: dict[str, float | str | None]


class CounterfactualRequest(BaseModel):
    row: dict[str, float | str | None]
    target_label: str | None = None


class CrossValidateRequest(BaseModel):
    target_column: str
    criterion: Literal["id3", "c45"] = "id3"
    max_depth: int | None = Field(default=None, ge=0)
    min_samples_leaf: int = Field(default=1, ge=1)
    k: int = Field(default=10, ge=2)
    seed: int = 42
    excluded_features: list[str] = Field(default_factory=list)
    # Kiểu cột người dùng tự chọn; cột không nêu thì hệ thống tự nhận.
    column_types: dict[str, Literal["categorical", "numeric"]] = Field(default_factory=dict)


class FairnessRequest(BaseModel):
    sensitive_feature: str
    positive_label: str
    min_group_size: int = Field(default=30, ge=1)
