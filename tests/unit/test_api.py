"""Kiểm thử API FastAPI (7 endpoint cố định, xử lý lỗi 4xx tiếng Việt)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_full_api_workflow_and_errors() -> None:
    csv_bytes = (
        b"tuoi,thu_nhap,duyet\n"
        b"22,5,Khong\n"
        b"25,6,Khong\n"
        b"30,15,Co\n"
        b"35,20,Co\n"
        b"40,18,Co\n"
        b"20,4,Khong\n"
    )

    # Tải CSV hợp lệ
    up = client.post("/datasets", files={"file": ("demo.csv", csv_bytes, "text/csv")})
    assert up.status_code == 200
    ds_id = up.json()["dataset_id"]
    assert up.json()["columns"] == ["tuoi", "thu_nhap", "duyet"]

    # Lỗi CSV rỗng -> 400
    bad_up = client.post("/datasets", files={"file": ("empty.csv", b"", "text/csv")})
    assert bad_up.status_code == 400

    # Dựng cây
    build = client.post(
        "/trees",
        json={"dataset_id": ds_id, "target_column": "duyet", "criterion": "id3"},
    )
    assert build.status_code == 200
    tree_id = build.json()["tree_id"]
    assert build.json()["nodes"] >= 1

    # Không tồn tại dataset_id -> 404
    assert (
        client.post("/trees", json={"dataset_id": "missing", "target_column": "duyet"}).status_code
        == 404
    )

    # Dự đoán + giải thích
    pred = client.post(f"/trees/{tree_id}/predict", json={"row": {"tuoi": 24, "thu_nhap": 5}})
    assert pred.status_code == 200
    assert "rule_text" in pred.json()

    # Xuất quy tắc
    rules = client.get(f"/trees/{tree_id}/rules")
    assert rules.status_code == 200
    assert rules.json()["count"] >= 1

    # Phản thực tế
    cf = client.post(
        f"/trees/{tree_id}/counterfactual",
        json={"row": {"tuoi": 24, "thu_nhap": 5}, "target_label": "Co"},
    )
    assert cf.status_code == 200
    assert "found" in cf.json()

    # Cắt tỉa
    pruned = client.post(f"/trees/{tree_id}/prune")
    assert pruned.status_code == 200
    assert pruned.json()["nodes_after"] <= pruned.json()["nodes_before"]
    assert "val_accuracy_before" in pruned.json()
    assert "test_accuracy_after" in pruned.json()

    # tree_id không tồn tại -> 404
    assert client.post("/trees/nope/prune").status_code == 404
    assert client.get("/trees/nope/rules").status_code == 404
