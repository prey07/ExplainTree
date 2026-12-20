"""Kiểm thử đơn vị cho module xử lý dữ liệu và chọn ngưỡng (F1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from explaintree.data import (
    DataFormatError,
    apply_imputer,
    best_numeric_threshold,
    entropy_from_counts,
    find_candidate_thresholds,
    fit_imputer,
    load_csv,
    train_test_split,
)


def test_load_csv_from_text_and_types() -> None:
    csv_text = "age,city,income\n25,Hanoi,<=50K\n40,?,>50K\nNA,HCM,<=50K\n"
    ds = load_csv(csv_text, target_column="income", from_text=True)

    assert len(ds) == 3
    assert ds.features == ["age", "city"]
    assert ds.feature_types == {"age": "numeric", "city": "categorical"}
    assert ds.missing_counts == {"age": 1, "city": 1}
    assert ds.rows[0]["age"] == 25.0
    assert ds.rows[1]["city"] is None


def test_load_csv_from_file_and_custom_types(tmp_path: Path) -> None:
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text("code,score,label\n1,10,yes\n2,20,no\n", encoding="utf-8")

    ds = load_csv(csv_file, target_column="label", column_types={"code": "categorical"})
    assert ds.feature_types["code"] == "categorical"
    assert ds.rows[0]["code"] == "1"
    assert ds.rows[0]["score"] == 10.0


@pytest.mark.parametrize(
    ("csv_text", "target", "expected_msg"),
    [
        ("", "y", "rỗng"),
        ("a,y\n", "y", "ít nhất 1 dòng"),
        ("a,,y\n1,2,yes\n", "y", "tên cột rỗng"),
        ("a,a,y\n1,2,yes\n", "y", "trùng lặp"),
        ("a,b\n1,2\n", "y", "Không tìm thấy cột mục tiêu"),
        ("a,y\n1\n", "y", "không khớp tiêu đề"),
        ("a,y\n1,?\n", "y", "thiếu nhãn"),
    ],
)
def test_load_csv_errors(csv_text: str, target: str, expected_msg: str) -> None:
    with pytest.raises(DataFormatError, match=expected_msg):
        load_csv(csv_text, target_column=target, from_text=True)


def test_load_csv_missing_file_and_bad_encoding(tmp_path: Path) -> None:
    with pytest.raises(DataFormatError, match="Không tìm thấy tệp"):
        load_csv(tmp_path / "not_found.csv", target_column="y")

    bad_file = tmp_path / "bad.csv"
    bad_file.write_bytes(b"\xff\xfe\x00\x00")
    with pytest.raises(DataFormatError, match="UTF-8"):
        load_csv(bad_file, target_column="y")


def test_load_csv_invalid_numeric_override() -> None:
    with pytest.raises(DataFormatError, match="không phải số hợp lệ"):
        load_csv("a,y\nabc,yes\n", target_column="y", from_text=True, column_types={"a": "numeric"})


def test_imputer_no_leakage_and_info() -> None:
    train_csv = "x,cat,y\n10,b,0\n20,a,1\n30,a,1\n?,b,0\n"
    test_csv = "x,cat,y\n?, ?,1\n1000,c,0\n"
    train_ds = load_csv(train_csv, "y", from_text=True)
    test_ds = load_csv(test_csv, "y", from_text=True)

    plan = fit_imputer(train_ds)
    # Tập train có x=[10, 20, 30] -> median=20; cat=[b, a, a, b] -> hòa, chọn 'a'
    assert plan.fill_values["x"] == 20.0
    assert plan.fill_values["cat"] == "a"

    filled_test = apply_imputer(test_ds, plan)
    assert filled_test.rows[0]["x"] == 20.0
    assert filled_test.rows[0]["cat"] == "a"
    assert "median = 20" in filled_test.imputation_info["x"]
    assert "đã điền 1 ô" in filled_test.imputation_info["cat"]


def test_imputer_all_missing_raises() -> None:
    ds = load_csv("x,y\n?,0\n?,1\n", "y", from_text=True, column_types={"x": "numeric"})
    with pytest.raises(DataFormatError, match="toàn giá trị thiếu"):
        fit_imputer(ds)

    ds_cat = load_csv("x,y\n?,0\n?,1\n", "y", from_text=True)
    with pytest.raises(DataFormatError, match="toàn giá trị thiếu"):
        fit_imputer(ds_cat)


def test_train_test_split_reproducible_and_errors() -> None:
    csv_text = "x,y\n" + "\n".join(f"{i},{i % 2}" for i in range(10))
    ds = load_csv(csv_text, "y", from_text=True)

    tr1, te1 = train_test_split(ds, test_ratio=0.3, seed=123)
    tr2, te2 = train_test_split(ds, test_ratio=0.3, seed=123)
    assert len(tr1) == 7
    assert len(te1) == 3
    assert tr1.rows == tr2.rows
    assert te1.rows == te2.rows

    with pytest.raises(DataFormatError):
        train_test_split(ds, test_ratio=1.2)

    tiny = load_csv("x,y\n1,0\n", "y", from_text=True)
    with pytest.raises(DataFormatError):
        train_test_split(tiny)


def test_threshold_and_entropy() -> None:
    assert entropy_from_counts({}, 0) == 0.0
    assert entropy_from_counts({"a": 2, "b": 2}, 4) == pytest.approx(1.0)

    values = [5.0, 7.0, 10.0, 12.0, 15.0]
    labels = ["No", "No", "Yes", "Yes", "Yes"]
    assert find_candidate_thresholds(values, labels) == [8.5]

    res_id3 = best_numeric_threshold(values, labels, criterion="id3")
    res_c45 = best_numeric_threshold(values, labels, criterion="c45")
    assert res_id3 is not None and res_id3.threshold == 8.5
    assert res_c45 is not None and res_c45.threshold == 8.5

    assert best_numeric_threshold([1.0, 1.0], ["a", "b"]) is None
    assert best_numeric_threshold([1.0], ["a"]) is None
    assert find_candidate_thresholds([1.0], ["a"]) == []

    with pytest.raises(ValueError):
        find_candidate_thresholds([1.0, 2.0], ["a"])
    with pytest.raises(ValueError):
        best_numeric_threshold([1.0, 2.0], ["a"])
