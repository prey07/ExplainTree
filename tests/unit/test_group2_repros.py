"""Kiểm thử tái hiện các lỗi Nhóm 2 (FAIL trước khi sửa, PASS sau khi sửa)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app
from explaintree.data import load_csv, train_val_test_split
from explaintree.eval import group_fairness_audit


def test_2_1_three_way_split_and_api_val_test_separation() -> None:
    ds = load_csv(
        "x,y\n" + "\n".join(f"{i},{'yes' if i % 2 == 0 else 'no'}" for i in range(20)),
        "y",
        from_text=True,
    )
    tr, val, te = train_val_test_split(ds, val_ratio=0.2, test_ratio=0.2, seed=42)
    assert len(tr) == 12
    assert len(val) == 4
    assert len(te) == 4

    client = TestClient(app)
    csv_bytes = (
        b"x,y\n"
        + b"\n".join(f"{i},{'yes' if i >= 10 else 'no'}".encode() for i in range(20))
    )
    up = client.post("/datasets", files={"file": ("d.csv", csv_bytes, "text/csv")})
    ds_id = up.json()["dataset_id"]

    # Tổng val_ratio + test_ratio >= 1.0 phải trả 400.
    bad = client.post(
        "/trees",
        json={"dataset_id": ds_id, "target_column": "y", "val_ratio": 0.5, "test_ratio": 0.5},
    )
    assert bad.status_code == 400

    build = client.post(
        "/trees",
        json={"dataset_id": ds_id, "target_column": "y", "val_ratio": 0.2, "test_ratio": 0.2},
    )
    assert build.status_code == 200
    assert "val_accuracy" in build.json()
    assert "test_accuracy" in build.json()

    tree_id = build.json()["tree_id"]
    pruned = client.post(f"/trees/{tree_id}/prune")
    assert pruned.status_code == 200
    body = pruned.json()
    assert "val_accuracy_before" in body
    assert "val_accuracy_after" in body
    assert "test_accuracy_before" in body
    assert "test_accuracy_after" in body


def test_2_3_fairness_wilson_ci_and_min_group_size() -> None:
    # Nhóm C chỉ có 2 mẫu (< min_group_size=30), không được dùng tính dp_diff.
    preds = ["yes"] * 20 + ["no"] * 10 + ["yes"] * 10 + ["no"] * 20 + ["yes", "yes"]
    groups = ["A"] * 30 + ["B"] * 30 + ["C"] * 2
    rep = group_fairness_audit(
        preds,
        groups,
        sensitive_feature="race",
        positive_label="yes",
        min_group_size=30,
    )
    assert rep.sufficient_sample["A"] is True
    assert rep.sufficient_sample["B"] is True
    assert rep.sufficient_sample["C"] is False
    assert "C" in rep.wilson_ci
    lo_a, hi_a = rep.wilson_ci["A"]
    assert 0.0 <= lo_a < rep.positive_rates["A"] < hi_a <= 1.0
    # dp_diff chỉ tính giữa A (20/30) và B (10/30) = 1/3, bỏ qua C (2/2).
    assert rep.demographic_parity_diff == pytest.approx(1.0 / 3.0)


def test_2_4_loader_drop_missing_target_and_custom_missing_tokens() -> None:
    csv_text = "x,y\n1,yes\nNA,no\n2,?\n"
    # Khi cấu hình missing_tokens chỉ gồm ("?",) thì "NA" không bị coi là thiếu.
    ds = load_csv(
        csv_text,
        "y",
        from_text=True,
        missing_tokens=("?",),
        drop_missing_target=True,
    )
    assert len(ds) == 2
    assert ds.dropped_target_rows == 1
    assert ds.missing_counts["x"] == 0
