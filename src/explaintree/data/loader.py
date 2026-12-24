"""Đọc tệp CSV, nhận diện kiểu cột và kiểm tra định dạng dữ liệu (F1)."""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

ColumnType = Literal["numeric", "categorical"]
ValueType = float | str | None
DEFAULT_MISSING_TOKENS: tuple[str, ...] = ("", "?", "NA", "na", "N/A", "null", "None")


class DataFormatError(ValueError):
    """Lỗi định dạng dữ liệu đầu vào kèm thông điệp tiếng Việt."""


@dataclass
class Dataset:
    """Biểu diễn tập dữ liệu bảng D đã chuẩn hóa kiểu cột."""

    features: list[str]
    target: str
    feature_types: dict[str, ColumnType]
    rows: list[dict[str, ValueType]]
    labels: list[str]
    missing_counts: dict[str, int] = field(default_factory=dict)
    imputation_info: dict[str, str] = field(default_factory=dict)
    dropped_target_rows: int = 0

    def __len__(self) -> int:
        return len(self.rows)


def _is_finite_float(raw: str) -> bool:
    """Kiểm tra chuỗi có chuyển thành số thực hữu hạn được không."""
    try:
        val = float(raw)
    except ValueError:
        return False
    return math.isfinite(val)


def _infer_column_type(values: list[str], missing_tokens: set[str]) -> ColumnType:
    """Suy ra kiểu cột: chỉ là numeric khi mọi ô không thiếu đều là số hữu hạn."""
    non_missing = [v.strip() for v in values if v.strip() not in missing_tokens]
    if not non_missing:
        return "categorical"
    if all(_is_finite_float(v) for v in non_missing):
        return "numeric"
    return "categorical"


def _read_raw_csv(source: str | Path, from_text: bool) -> list[list[str]]:
    """Đọc toàn bộ dòng CSV và kiểm tra lỗi cấu trúc cơ bản."""
    if from_text:
        text = str(source)
    else:
        path = Path(source)
        if not path.is_file():
            raise DataFormatError(f"Không tìm thấy tệp dữ liệu: {path}")
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            raise DataFormatError("Tệp CSV không đúng mã hóa UTF-8.") from exc

    if not text.strip():
        raise DataFormatError("Tệp CSV rỗng, không có dữ liệu.")
    return [row for row in csv.reader(io.StringIO(text)) if any(cell.strip() for cell in row)]


def _validate_header(header: list[str], target_column: str) -> list[str]:
    """Chuẩn hóa tên cột, kiểm tra trùng lặp và sự tồn tại của cột mục tiêu."""
    columns = [col.strip() for col in header]
    if any(not col for col in columns):
        raise DataFormatError("Dòng tiêu đề CSV chứa tên cột rỗng.")
    if len(set(columns)) != len(columns):
        raise DataFormatError("Dòng tiêu đề CSV có tên cột bị trùng lặp.")
    if target_column not in columns:
        raise DataFormatError(f"Không tìm thấy cột mục tiêu '{target_column}' trong CSV.")
    return columns


def _parse_cell(raw: str, col_type: ColumnType, missing_tokens: set[str]) -> ValueType:
    """Chuyển một ô CSV sang float, str hoặc None nếu là giá trị thiếu."""
    cleaned = raw.strip()
    if cleaned in missing_tokens:
        return None
    if col_type == "numeric":
        if not _is_finite_float(cleaned):
            raise DataFormatError(f"Giá trị '{cleaned}' không phải số hợp lệ cho cột numeric.")
        return float(cleaned)
    return cleaned


def load_csv(
    source: str | Path,
    target_column: str,
    *,
    from_text: bool = False,
    missing_tokens: tuple[str, ...] = DEFAULT_MISSING_TOKENS,
    column_types: dict[str, ColumnType] | None = None,
    drop_missing_target: bool = False,
) -> Dataset:
    """Đọc dữ liệu CSV và trả về Dataset với kiểu cột và thống kê ô trống.

    Mặc định coi các chuỗi ``"", "?", "NA", "na", "N/A", "null", "None"`` là giá trị thiếu;
    có thể tùy chỉnh qua ``missing_tokens``. Nếu ``drop_missing_target=True``, các dòng
    thiếu nhãn mục tiêu sẽ bị loại bỏ và ghi nhận số lượng vào ``dropped_target_rows``.
    """
    raw_rows = _read_raw_csv(source, from_text=from_text)
    if len(raw_rows) < 2:
        raise DataFormatError("Tệp CSV cần ít nhất 1 dòng tiêu đề và 1 dòng dữ liệu.")

    columns = _validate_header(raw_rows[0], target_column)
    data_rows = raw_rows[1:]
    for idx, row in enumerate(data_rows, start=2):
        if len(row) != len(columns):
            raise DataFormatError(
                f"Dòng {idx} có {len(row)} cột, không khớp tiêu đề ({len(columns)} cột)."
            )

    missing_set = set(missing_tokens)
    features = [col for col in columns if col != target_column]
    col_values: dict[str, list[str]] = {
        col: [row[c_idx] for row in data_rows] for c_idx, col in enumerate(columns)
    }

    inferred_types: dict[str, ColumnType] = {}
    for feat in features:
        if column_types and feat in column_types:
            inferred_types[feat] = column_types[feat]
        else:
            inferred_types[feat] = _infer_column_type(col_values[feat], missing_set)

    return _build_dataset(
        columns,
        features,
        target_column,
        inferred_types,
        data_rows,
        missing_set,
        drop_missing_target=drop_missing_target,
    )


def _build_dataset(
    columns: list[str],
    features: list[str],
    target_column: str,
    feature_types: dict[str, ColumnType],
    data_rows: list[list[str]],
    missing_set: set[str],
    *,
    drop_missing_target: bool = False,
) -> Dataset:
    """Tạo đối tượng Dataset từ các dòng đã kiểm tra hợp lệ."""
    col_index = {col: idx for idx, col in enumerate(columns)}
    target_idx = col_index[target_column]
    missing_counts = {feat: 0 for feat in features}
    parsed_rows: list[dict[str, ValueType]] = []
    labels: list[str] = []
    dropped = 0

    for row_num, raw_row in enumerate(data_rows, start=2):
        raw_label = raw_row[target_idx].strip()
        if raw_label in missing_set:
            if drop_missing_target:
                dropped += 1
                continue
            raise DataFormatError(f"Dòng {row_num} bị thiếu nhãn ở cột mục tiêu '{target_column}'.")
        labels.append(raw_label)

        row_dict: dict[str, ValueType] = {}
        for feat in features:
            val = _parse_cell(raw_row[col_index[feat]], feature_types[feat], missing_set)
            if val is None:
                missing_counts[feat] += 1
            row_dict[feat] = val
        parsed_rows.append(row_dict)

    return Dataset(
        features=features,
        target=target_column,
        feature_types=feature_types,
        rows=parsed_rows,
        labels=labels,
        missing_counts=missing_counts,
        dropped_target_rows=dropped,
    )
