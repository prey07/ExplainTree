"""Kiểm thử 2 endpoint mới: kiểm chứng chéo 10 lần và kiểm tra công bằng."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app


def test_cross_validate_and_fairness_endpoints() -> None:
    client = TestClient(app)
    rows = ["thu_nhap,gioi_tinh,duyet"]
    for i in range(40):
        gioi_tinh = "Nam" if i % 2 == 0 else "Nu"
        thu_nhap = 10 + (i % 5) * 8
        duyet = "Co" if thu_nhap >= 26 else "Khong"
        rows.append(f"{thu_nhap},{gioi_tinh},{duyet}")
    csv_bytes = ("\n".join(rows) + "\n").encode("utf-8")

    up = client.post("/datasets", files={"file": ("loan.csv", csv_bytes, "text/csv")})
    assert up.status_code == 200
    ds_id = up.json()["dataset_id"]
    assert len(up.json()["preview_rows"]) == 8

    # Kiểm chứng chéo 10 lần
    cv_resp = client.post(
        f"/datasets/{ds_id}/cross-validate",
        json={"target_column": "duyet", "criterion": "c45", "k": 10},
    )
    assert cv_resp.status_code == 200
    cv_data = cv_resp.json()
    assert cv_data["k"] == 10
    assert len(cv_data["accuracies"]) == 10
    assert 0.0 <= cv_data["mean_accuracy"] <= 1.0
    assert 0.0 <= cv_data["mean_f1_macro"] <= 1.0

    # Lỗi 404 khi không tìm thấy dataset
    assert (
        client.post(
            "/datasets/missing_id/cross-validate",
            json={"target_column": "duyet"},
        ).status_code
        == 404
    )

    # Dựng cây để kiểm tra công bằng
    tree_resp = client.post(
        "/trees",
        json={"dataset_id": ds_id, "target_column": "duyet", "val_ratio": 0.2, "test_ratio": 0.4},
    )
    assert tree_resp.status_code == 200
    tree_id = tree_resp.json()["tree_id"]

    fair_resp = client.post(
        f"/trees/{tree_id}/fairness",
        json={"sensitive_feature": "gioi_tinh", "positive_label": "Co", "min_group_size": 5},
    )
    assert fair_resp.status_code == 200
    fair_data = fair_resp.json()
    assert set(fair_data["group_counts"].keys()) == {"Nam", "Nu"}
    assert "wilson_ci" in fair_data
    assert "demographic_parity_diff" in fair_data

    # Lỗi 400 nếu cột nhạy cảm không tồn tại; 404 nếu không tìm thấy tree
    assert (
        client.post(
            f"/trees/{tree_id}/fairness",
            json={"sensitive_feature": "khong_co", "positive_label": "Co"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/trees/missing_tree/fairness",
            json={"sensitive_feature": "gioi_tinh", "positive_label": "Co"},
        ).status_code
        == 404
    )
