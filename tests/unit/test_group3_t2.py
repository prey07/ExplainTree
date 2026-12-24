"""Kiểm thử tái hiện T2: C4.5 chọn ngưỡng tối ưu theo IG rồi tính GR tại ngưỡng đó."""

from __future__ import annotations

import pytest

from explaintree.data import best_numeric_threshold


def test_t2_c45_picks_threshold_maximizing_ig_then_reports_gr() -> None:
    # Ngưỡng tối đa hóa IG là 4.5, trong khi GR thuần chọn 1.5 vì SplitInfo nhỏ hơn.
    # Theo T2 + C4.5 chuẩn, ngưỡng phải chọn theo IG (4.5) rồi mới tính GR tại ngưỡng đó.
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    labels = ["a", "b", "b", "a", "b", "b", "b", "b"]

    res_ig = best_numeric_threshold(values, labels, criterion="id3")
    res_gr = best_numeric_threshold(values, labels, criterion="c45")

    assert res_ig is not None and res_gr is not None
    assert res_ig.threshold == pytest.approx(4.5)
    assert res_gr.threshold == pytest.approx(res_ig.threshold)
