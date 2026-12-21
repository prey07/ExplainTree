"""Kiểm thử tái hiện các lỗi Nhóm 4 cho API (FAIL trước khi sửa, PASS sau khi sửa)."""

from __future__ import annotations

from fastapi.testclient import TestClient

import api.main as api_main


def test_4_1_csv_quoted_header_parsed_correctly() -> None:
    client = TestClient(api_main.app)
    csv_bytes = b'"tuoi, nam",ket_qua\n25,Co\n30,Khong\n'
    resp = client.post("/datasets", files={"file": ("quoted.csv", csv_bytes, "text/csv")})
    assert resp.status_code == 200
    assert resp.json()["columns"] == ["tuoi, nam", "ket_qua"]


def test_4_2_upload_size_limit_returns_413(monkeypatch: object) -> None:
    client = TestClient(api_main.app)
    # Giả lập giới hạn nhỏ để test không cần cấp phát hàng chục MB.
    monkeypatch.setattr(api_main, "MAX_UPLOAD_BYTES", 32)  # type: ignore[attr-defined]
    big_bytes = b"a,b\n" + b"1,2\n" * 20
    resp = client.post("/datasets", files={"file": ("big.csv", big_bytes, "text/csv")})
    assert resp.status_code == 413


def test_4_3_memory_eviction_keeps_bounded_store(monkeypatch: object) -> None:
    client = TestClient(api_main.app)
    api_main._DATASETS.clear()
    monkeypatch.setattr(api_main, "MAX_STORED_ITEMS", 2)  # type: ignore[attr-defined]
    csv_bytes = b"a,y\n1,yes\n2,no\n"
    ids = [
        client.post("/datasets", files={"file": ("d.csv", csv_bytes, "text/csv")}).json()[
            "dataset_id"
        ]
        for _ in range(3)
    ]
    assert len(api_main._DATASETS) == 2
    assert ids[0] not in api_main._DATASETS
    assert ids[1] in api_main._DATASETS and ids[2] in api_main._DATASETS


def test_4_4_cors_does_not_use_wildcard_with_credentials() -> None:
    cors_mw = [m for m in api_main.app.user_middleware if "CORSMiddleware" in str(m.cls)]
    assert len(cors_mw) == 1
    origins = cors_mw[0].kwargs.get("allow_origins", [])
    assert isinstance(origins, list)
    assert "*" not in origins
    assert "http://localhost:5173" in origins
