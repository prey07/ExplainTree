"""Xử lý giá trị thiếu trên tập huấn luyện và chia tập dữ liệu (F1, R4)."""

from __future__ import annotations

import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass

from explaintree.data.loader import ColumnType, DataFormatError, Dataset, ValueType


@dataclass
class ImputationPlan:
    """Kế hoạch điền giá trị thiếu học từ tập huấn luyện để tránh rò rỉ dữ liệu."""

    fill_values: dict[str, float | str]
    strategies: dict[str, str]


def _compute_mode(values: list[str], feature: str) -> str:
    """Tìm giá trị phổ biến nhất; hòa thì chọn theo thứ tự từ điển để tái lập."""
    if not values:
        raise DataFormatError(f"Cột '{feature}' toàn giá trị thiếu trong tập huấn luyện.")
    counts = Counter(values)
    max_freq = max(counts.values())
    candidates = [val for val, freq in counts.items() if freq == max_freq]
    return min(candidates)


def _compute_median(values: list[float], feature: str) -> float:
    """Tính trung vị cho cột liên tục trên tập huấn luyện."""
    if not values:
        raise DataFormatError(f"Cột '{feature}' toàn giá trị thiếu trong tập huấn luyện.")
    return float(statistics.median(values))


def fit_imputer(train_dataset: Dataset) -> ImputationPlan:
    """Học giá trị điền (mode cho rời rạc, trung vị cho liên tục) chỉ từ tập huấn luyện."""
    fill_values: dict[str, float | str] = {}
    strategies: dict[str, str] = {}

    for feat in train_dataset.features:
        col_type = train_dataset.feature_types[feat]
        non_missing = [row[feat] for row in train_dataset.rows if row[feat] is not None]
        if col_type == "numeric":
            num_vals = [float(v) for v in non_missing if isinstance(v, (int, float))]
            med = _compute_median(num_vals, feat)
            fill_values[feat] = med
            strategies[feat] = f"trung vị (median = {med:.4g})"
        else:
            str_vals = [str(v) for v in non_missing]
            mode = _compute_mode(str_vals, feat)
            fill_values[feat] = mode
            strategies[feat] = f"phổ biến nhất (mode = '{mode}')"

    return ImputationPlan(fill_values=fill_values, strategies=strategies)


def apply_imputer(dataset: Dataset, plan: ImputationPlan) -> Dataset:
    """Điền giá trị thiếu theo ImputationPlan và ghi cách xử lý vào kết quả."""
    new_rows: list[dict[str, ValueType]] = []
    filled_counts = {feat: 0 for feat in dataset.features}

    for row in dataset.rows:
        new_row: dict[str, ValueType] = {}
        for feat in dataset.features:
            val = row[feat]
            if val is None:
                new_row[feat] = plan.fill_values[feat]
                filled_counts[feat] += 1
            else:
                new_row[feat] = val
        new_rows.append(new_row)

    info = {
        feat: f"{plan.strategies[feat]}; đã điền {filled_counts[feat]} ô"
        for feat in dataset.features
    }
    return Dataset(
        features=list(dataset.features),
        target=dataset.target,
        feature_types=dict(dataset.feature_types),
        rows=new_rows,
        labels=list(dataset.labels),
        missing_counts=dict(dataset.missing_counts),
        imputation_info=info,
    )


def complete_row(
    row: dict[str, ValueType],
    plan: ImputationPlan,
    feature_types: dict[str, ColumnType],
) -> tuple[dict[str, ValueType], dict[str, ValueType]]:
    """Chuẩn hóa một hồ sơ mới: đổi chuỗi số thành số, điền ô trống như khi huấn luyện.

    Trả về (hồ sơ đầy đủ, các ô đã điền). Ví dụ: thiếu ``tuoi`` thì điền trung vị tập huấn luyện.
    """
    full: dict[str, ValueType] = {}
    filled: dict[str, ValueType] = {}
    for feat, col_type in feature_types.items():
        val = row.get(feat)
        if val is None or str(val).strip() == "":
            filled[feat] = full[feat] = plan.fill_values[feat]
        elif col_type == "numeric":
            try:
                full[feat] = float(val)
            except ValueError as exc:
                raise DataFormatError(f"Giá trị '{val}' ở cột '{feat}' phải là số.") from exc
            if not math.isfinite(float(val)):
                raise DataFormatError(f"Giá trị '{val}' ở cột '{feat}' phải là số hữu hạn.")
        elif isinstance(val, float) and val.is_integer():
            # JSON biến mã 1 thành 1.0, trong khi CSV ghi "1".
            full[feat] = str(int(val))
        else:
            full[feat] = str(val).strip()
    return full, filled


def train_test_split(
    dataset: Dataset,
    test_ratio: float = 0.2,
    seed: int = 42,
) -> tuple[Dataset, Dataset]:
    """Chia ngẫu nhiên Dataset thành (tập huấn luyện, tập kiểm tra) với seed cố định."""
    if not 0.0 < test_ratio < 1.0:
        raise DataFormatError("Tỷ lệ tập kiểm tra phải nằm trong khoảng (0, 1).")
    if len(dataset) < 2:
        raise DataFormatError("Cần ít nhất 2 mẫu để chia tập huấn luyện và tập kiểm tra.")

    indices = list(range(len(dataset)))
    rng = random.Random(seed)
    rng.shuffle(indices)

    test_size = max(1, round(len(dataset) * test_ratio))
    if test_size >= len(dataset):
        test_size = len(dataset) - 1

    test_idx = indices[:test_size]
    train_idx = indices[test_size:]
    return _subset_dataset(dataset, train_idx), _subset_dataset(dataset, test_idx)


def train_val_test_split(
    dataset: Dataset,
    val_ratio: float = 0.2,
    test_ratio: float = 0.2,
    seed: int = 42,
) -> tuple[Dataset, Dataset, Dataset]:
    """Chia ngẫu nhiên Dataset thành 3 tập: (huấn luyện, kiểm định, kiểm tra)."""
    if val_ratio <= 0.0 or test_ratio <= 0.0 or (val_ratio + test_ratio) >= 1.0:
        raise DataFormatError(
            "Tỷ lệ val_ratio và test_ratio phải > 0 và có tổng nhỏ hơn 1."
        )
    if len(dataset) < 3:
        raise DataFormatError("Cần ít nhất 3 mẫu để chia 3 tập huấn luyện/kiểm định/kiểm tra.")

    indices = list(range(len(dataset)))
    random.Random(seed).shuffle(indices)

    val_size = max(1, round(len(dataset) * val_ratio))
    test_size = max(1, round(len(dataset) * test_ratio))
    if val_size + test_size >= len(dataset):
        test_size = max(1, (len(dataset) - 1) // 2)
        val_size = max(1, len(dataset) - 1 - test_size)

    test_idx = indices[:test_size]
    val_idx = indices[test_size : test_size + val_size]
    train_idx = indices[test_size + val_size :]
    return (
        _subset_dataset(dataset, train_idx),
        _subset_dataset(dataset, val_idx),
        _subset_dataset(dataset, test_idx),
    )


def _subset_dataset(dataset: Dataset, indices: list[int]) -> Dataset:
    """Trích một tập con các dòng theo danh sách chỉ số."""
    rows = [dict(dataset.rows[i]) for i in indices]
    labels = [dataset.labels[i] for i in indices]
    missing_counts = {
        feat: sum(1 for r in rows if r[feat] is None) for feat in dataset.features
    }
    return Dataset(
        features=list(dataset.features),
        target=dataset.target,
        feature_types=dict(dataset.feature_types),
        rows=rows,
        labels=labels,
        missing_counts=missing_counts,
        imputation_info=dict(dataset.imputation_info),
    )
