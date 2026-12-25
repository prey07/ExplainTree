"""Kiểm thử hồi quy cho các lỗi API: cây sâu, CSV lạ, giữ cả hai cây, cột loại khỏi huấn luyện."""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def _upload(csv_text: str) -> str:
    resp = client.post("/datasets", files={"file": ("d.csv", csv_text.encode(), "text/csv")})
    assert resp.status_code == 200, resp.text
    return str(resp.json()["dataset_id"])


def _noisy_csv() -> str:
    rng = random.Random(7)
    lines = ["thu_nhap,nhom,nghe,duyet"]
    for _ in range(200):
        income = rng.randint(5, 60)
        good = (income > 30) != (rng.random() < 0.2)
        lines.append(f"{income},{rng.choice('MN')},{rng.choice('abc')},{'Co' if good else 'Khong'}")
    return "\n".join(lines)


def _build(ds_id: str, **extra: object) -> dict[str, object]:
    resp = client.post("/trees", json={"dataset_id": ds_id, "target_column": "duyet", **extra})
    assert resp.status_code == 200, resp.text
    return dict(resp.json())


def test_very_deep_tree_is_returned() -> None:
    # Nhãn xen kẽ theo khối lớn dần làm cây lệch hẳn một bên, sâu hơn 60 tầng.
    lines = ["x,y"]
    value = 0
    for block in range(130):
        for _ in range(3):
            value += 1
            lines.append(f"{value},{'ab'[block % 2]}")
    ds_id = _upload("\n".join(lines))
    resp = client.post("/trees", json={"dataset_id": ds_id, "target_column": "y"})
    assert resp.status_code == 200
    assert resp.json()["depth"] > 60


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("a,b\n" + "x" * 200_000 + ",1\n", "quá dài"),
        ("a;b\n1;2\n", "dấu phẩy"),
        ("a,b\n1,2\n1\n", "Dòng 3"),
    ],
)
def test_bad_csv_returns_vietnamese_400(body: str, message: str) -> None:
    resp = client.post("/datasets", files={"file": ("d.csv", body.encode(), "text/csv")})
    assert resp.status_code == 400
    assert message in resp.json()["detail"]


def test_missing_cells_in_last_column_do_not_block_upload() -> None:
    resp = client.post("/datasets", files={"file": ("d.csv", b"y,a\nco,1\nkhong,?\n", "text/csv")})
    assert resp.status_code == 200
    assert resp.json()["missing_counts"] == {"y": 0, "a": 1}
    assert resp.json()["column_types"]["a"] == "numeric"


def test_validation_error_is_a_vietnamese_sentence() -> None:
    resp = client.post("/trees", json={"dataset_id": "x", "target_column": "y", "max_depth": -1})
    assert resp.status_code == 422
    assert resp.json()["detail"] == "Độ sâu tối đa phải lớn hơn hoặc bằng 0."


def test_prune_keeps_both_trees_and_is_repeatable() -> None:
    built = _build(_upload(_noisy_csv()))
    url = f"/trees/{built['tree_id']}"
    assert client.get(f"{url}/rules?version=pruned").status_code == 400
    full_rules = client.get(f"{url}/rules").json()

    first = client.post(f"{url}/prune").json()
    assert first["nodes_after"] < first["nodes_before"] == built["nodes"]
    assert client.post(f"{url}/prune").json() == first
    assert client.get(f"{url}/rules?version=full").json() == full_rules
    assert client.get(f"{url}/rules?version=pruned").json()["count"] < full_rules["count"]
    assert client.get(f"{url}/rules").json() == client.get(f"{url}/rules?version=pruned").json()


def test_predict_fills_blanks_and_rejects_text_in_numeric_column() -> None:
    url = f"/trees/{_build(_upload(_noisy_csv()))['tree_id']}/predict"
    blank = client.post(url, json={"row": {"thu_nhap": None, "nghe": "a"}}).json()
    assert set(blank["filled_values"]) == {"thu_nhap", "nhom"}
    as_text = client.post(url, json={"row": {"thu_nhap": "50", "nhom": "M", "nghe": "a"}}).json()
    as_number = client.post(url, json={"row": {"thu_nhap": 50, "nhom": "M", "nghe": "a"}}).json()
    assert as_text == as_number and as_text["filled_values"] == {}
    bad = client.post(url, json={"row": {"thu_nhap": "abc", "nhom": "M", "nghe": "a"}})
    assert bad.status_code == 400 and "thu_nhap" in bad.json()["detail"]


def test_excluded_feature_is_audited_but_not_learned() -> None:
    ds_id = _upload(_noisy_csv())
    built = _build(ds_id, excluded_features=["nhom"])
    assert built["features"] == ["thu_nhap", "nghe"]
    rules = client.get(f"/trees/{built['tree_id']}/rules").json()["rules"]
    assert all("nhom" not in rule["rule_text"] for rule in rules)

    body = {"sensitive_feature": "nhom", "positive_label": "Co", "min_group_size": 5}
    audit = client.post(f"/trees/{built['tree_id']}/fairness", json=body).json()
    assert audit["used_in_training"] is False
    assert set(audit["group_counts"]) == {"M", "N"}
    bad = {"dataset_id": ds_id, "target_column": "duyet", "excluded_features": ["la"]}
    assert client.post("/trees", json=bad).status_code == 400


def test_user_can_treat_numeric_code_as_categorical() -> None:
    # Mã 1, 2, 3 không có thứ tự: chỉ mã 2 được duyệt.
    ds_id = _upload("ma,duyet\n" + "1,Khong\n2,Co\n3,Khong\n" * 20)
    built = _build(ds_id, column_types={"ma": "categorical"})
    assert built["depth"] == 1 and built["leaves"] == 3
    assert _build(ds_id)["depth"] == 2

    url = f"/trees/{built['tree_id']}"
    for code in ("2", 2):
        answer = client.post(f"{url}/predict", json={"row": {"ma": code}}).json()
        assert answer["label"] == "Co" and answer["fallback_used"] is False
    found = client.post(f"{url}/counterfactual", json={"row": {"ma": "1"}}).json()
    assert found["changes"][0]["new_value"] == "2"
    audit = {"sensitive_feature": "ma", "positive_label": "Co"}
    groups = client.post(f"{url}/fairness", json=audit).json()["group_counts"]
    assert set(groups) == {"1", "2", "3"}


def test_column_types_apply_to_cross_validation_and_are_checked() -> None:
    ds_id = _upload("ma,duyet\n" + "1,Khong\n2,Co\n3,Khong\n" * 20)
    cv_url = f"/datasets/{ds_id}/cross-validate"
    body = {"target_column": "duyet", "max_depth": 1, "k": 5}
    as_number = client.post(cv_url, json=body).json()["mean_accuracy"]
    as_code = client.post(cv_url, json={**body, "column_types": {"ma": "categorical"}}).json()
    assert as_code["mean_accuracy"] == 1.0 > as_number

    base = {"dataset_id": ds_id, "target_column": "duyet"}
    unknown = client.post("/trees", json={**base, "column_types": {"la": "numeric"}})
    assert unknown.status_code == 400 and "la" in unknown.json()["detail"]
    assert client.post("/trees", json={**base, "column_types": {"ma": "x"}}).status_code == 422


def test_distinct_values_of_numeric_column_are_sorted_as_numbers() -> None:
    files = {"file": ("d.csv", b"ma,y\n10,a\n9,b\n", "text/csv")}
    assert client.post("/datasets", files=files).json()["distinct_values"]["ma"] == ["9", "10"]
