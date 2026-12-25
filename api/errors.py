"""Đổi lỗi kiểm tra tham số của FastAPI (422) thành câu tiếng Việt dễ hiểu (R6)."""

from __future__ import annotations

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_FIELD_NAMES = {
    "max_depth": "Độ sâu tối đa",
    "min_samples_leaf": "Số mẫu tối thiểu ở lá",
    "val_ratio": "Tỷ lệ kiểm định",
    "test_ratio": "Tỷ lệ kiểm tra",
    "min_group_size": "Cỡ nhóm tối thiểu",
    "k": "Số lần kiểm chứng chéo",
}


def _describe(error: dict[str, object]) -> str:
    """Ví dụ: max_depth = -1 cho 'Độ sâu tối đa phải lớn hơn hoặc bằng 0'."""
    loc = error.get("loc")
    field = str(loc[-1]) if isinstance(loc, (tuple, list)) and loc else "dữ liệu gửi lên"
    name = _FIELD_NAMES.get(field, f"Trường '{field}'")
    ctx = error.get("ctx")
    limits = ctx if isinstance(ctx, dict) else {}
    kind = str(error.get("type", ""))
    if kind == "greater_than_equal":
        return f"{name} phải lớn hơn hoặc bằng {limits.get('ge')}"
    if kind == "greater_than":
        return f"{name} phải lớn hơn {limits.get('gt')}"
    if kind == "less_than":
        return f"{name} phải nhỏ hơn {limits.get('lt')}"
    if kind == "missing":
        return f"{name} đang bị thiếu"
    return f"{name} không đúng định dạng"


async def validation_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Trả mã 422 với `detail` là một chuỗi, giống mọi lỗi khác của API."""
    errors = exc.errors() if isinstance(exc, RequestValidationError) else []
    message = "; ".join(_describe(dict(err)) for err in errors) or "Dữ liệu gửi lên không hợp lệ"
    return JSONResponse(status_code=422, content={"detail": message + "."})
