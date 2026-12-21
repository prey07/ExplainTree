# ExplainTree — Hệ hỗ trợ quyết định bằng cây quyết định có giải thích

Bài tập lớn môn Toán rời rạc (Đề tài 32), Trường Đại học Việt Nhật – ĐHQGHN.
ExplainTree là ứng dụng web cho phép tải dữ liệu bảng (CSV), dựng cây quyết định theo ID3/C4.5 (lõi tự cài đặt bằng Python thuần), cắt tỉa cây, giải thích từng dự đoán bằng quy tắc `NẾU … THÌ …` và phân tích phản thực tế tối tiểu.

> **Trạng thái hiện tại:** Đã hoàn thiện lõi thuật toán (`src/explaintree/`), dịch vụ FastAPI (`api/`), giao diện React (`web/`), kiểm thử tự động (51+ test, độ phủ nhánh lõi 97%), chứng minh toán học + Lean 4 (`lean/BooleanTree.lean`), và thực nghiệm trên 3 bộ dữ liệu UCI (`experiments/results/`). Đang hoàn thiện báo cáo LaTeX và kiểm chứng CI trên GitHub.

---

## Bản đồ thư mục

- `src/explaintree/`: Lõi thuật toán Python thuần (`data/`, `tree/`, `prune/`, `explain/`, `eval/`).
- `api/`: Dịch vụ REST FastAPI (chỉ gọi lõi, không chứa thuật toán).
- `web/`: Giao diện người dùng React (tiếng Việt).
- `tests/`: Kiểm thử đơn vị (`unit/`), đối chứng vét cạn (`bruteforce/`), thuộc tính (`property/`).
- `lean/`: Chứng minh hình thức bằng Lean 4.
- `data/`: Dữ liệu công khai (Adult, Mushroom, Credit Approval) và `DATA_SOURCES.md`.
- `experiments/`: Script thực nghiệm, đối chứng `scikit-learn`, đo hiệu năng và `results/`.
- `report/`: Báo cáo LaTeX (25–40 trang).
- `docs/`: `SPEC.md`, `CHECKLIST.md`, `de_cuong.md`, `AI_LOG.md`, `math/`, `ui/`.

---

## Cách cài đặt và chạy

### 1. Chạy cả hệ thống bằng Docker (một lệnh)
```bash
docker compose up --build
```
- Giao diện web: `http://localhost:5173` (hoặc cổng cấu hình trong `docker-compose.yml`)
- Tài liệu API: `http://localhost:8000/docs`

### 2. Dùng `Makefile` (Linux / macOS / Git Bash có `make`)
```bash
make test         # chạy ruff, mypy src api tests và pytest kèm độ phủ nhánh >= 85%
make run          # chạy docker compose up --build (API + giao diện web)
make experiments  # chạy toàn bộ thực nghiệm và xuất bảng/hình vào experiments/results/
```

### 3. Lệnh thủ công cho Windows (PowerShell, không có `make`)

**Thiết lập môi trường Python:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

**Chạy kiểm thử và kiểm tra mã nguồn (tương đương `make test`):**
```powershell
ruff check src api tests
mypy src api
pytest --cov=src/explaintree --cov-branch --cov-report=term-missing
```

**Chạy ứng dụng cục bộ (tương đương `make run`, mở 2 cửa sổ PowerShell):**
```powershell
# Cửa sổ 1 — Backend API:
.\.venv\Scripts\Activate.ps1
uvicorn api.main:app --reload --port 8000

# Cửa sổ 2 — Frontend Web:
cd web
npm install
npm run dev
```

**Chạy thực nghiệm (tương đương `make experiments`):**
```powershell
.\.venv\Scripts\Activate.ps1
python experiments/run_all.py
```
