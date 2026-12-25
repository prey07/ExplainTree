# CHECKLIST — Tiến độ bám sát yêu cầu của đề

Cách dùng: làm xong mục nào thì đổi `☐` thành `☑` và điền cột **Bằng chứng** (đường dẫn file hoặc lệnh đã chạy).
Mục nào chưa có bằng chứng thì **không được tick**.

## Chức năng (F)

| Mã | Yêu cầu | Nơi thực hiện | Bằng chứng | Xong |
|---|---|---|---|---|
| F1 | CSV, cột mục tiêu, rời rạc/liên tục, ngưỡng, giá trị thiếu | `src/explaintree/data/` | `src/explaintree/data/{loader,imputer,threshold}.py`, `pytest` 19 passed (phủ nhánh 98%), `ruff` & `mypy` sạch | ☑ |
| F2 | ID3 + C4.5, tham số, vẽ cây tương tác | `src/explaintree/tree/`, `web/` | `src/explaintree/tree/{node,metrics,builder}.py`, `web/src/TreeView.jsx` | ☑ |
| F3 | Cắt tỉa + so sánh trước/sau | `src/explaintree/prune/` | `src/explaintree/prune/rep.py`, `tests/unit/test_prune_explain_eval.py`, `tests/property/{test_explain_prune_property,test_prune_optimal_property}.py` (so với vét cạn mọi cách cắt) | ☑ |
| F4 | Đường đi quyết định, quy tắc NẾU-THÌ, xuất cả cây | `src/explaintree/explain/rules.py` | `src/explaintree/explain/rules.py`, `tests/property/test_explain_prune_property.py`, `tests/property/test_unseen_value_property.py` | ☑ |
| F5 | Phản thực tế | `src/explaintree/explain/counterfactual.py` | `src/explaintree/explain/counterfactual.py`, `tests/bruteforce/test_counterfactual_bruteforce.py`, `tests/property/test_unseen_value_property.py` | ☑ |

## Toán và chứng minh (T, M)

| Mã | Yêu cầu | Nơi thực hiện | Bằng chứng | Xong |
|---|---|---|---|---|
| T1 | IG ≥ 0, đẳng thức khi độc lập | `docs/math/T1_ig_nonneg.md` | `docs/math/T1_ig_nonneg.md`, `tests/property/test_ig_property.py` | ☑ |
| T2 | Ngưỡng chỉ ở điểm biên, O(n log n) | `docs/math/T2_threshold.md` | `docs/math/T2_threshold.md`, `tests/bruteforce/test_threshold_bruteforce.py`, `tests/property/test_threshold_property.py` | ☑ |
| T3 | Mọi hàm Boole có cây; có hàm cần 2ⁿ lá | `docs/math/T3_boolean_trees.md` | `docs/math/T3_boolean_trees.md` | ☑ |
| T4 | Phản thực tế tối tiểu | `docs/math/T4_counterfactual.md` | `docs/math/T4_counterfactual.md`, `tests/bruteforce/test_counterfactual_bruteforce.py`, `tests/property/test_unseen_value_property.py` | ☑ |
| M1 | Phát biểu hình thức | `docs/math/00_mo_hinh.md` | `docs/math/00_mo_hinh.md` | ☑ |
| M2 | Chứng minh đúng, trích nguồn | `docs/math/` | `docs/math/T1`–`T4` | ☑ |
| M3 | Độ phức tạp thời gian và bộ nhớ | `docs/math/01_do_phuc_tap.md` | `docs/math/01_do_phuc_tap.md` | ☑ |
| M5 | Gắn nhãn 3 loại kết quả | toàn bộ docs và báo cáo | Đã gắn nhãn trong `docs/math/` | ☑ |
| M6 | Lean 4, không `sorry`, `lake build` thành công | `lean/` | `lean/BooleanTree.lean` (chưa chạy `lake build` vì máy chưa cài Lean) | ☐ |
| M7 | Cận dưới (2ⁿ lá, từ T3) | `docs/math/T3_boolean_trees.md` | `docs/math/T3_boolean_trees.md` | ☑ |

## Nghiệm thu (N)

| Mã | Yêu cầu | Nơi thực hiện | Bằng chứng | Xong |
|---|---|---|---|---|
| N1 | ≥ 3 bộ dữ liệu có giấy phép; accuracy và F1, kiểm chứng chéo 10 lần | `data/`, `experiments/results/` | `experiments/results/summary.csv` (Credit, Mushroom, Adult) | ☑ |
| N2 | So với scikit-learn, giải thích khác biệt | `experiments/`, báo cáo | `experiments/results/summary.csv`, `experiments/results/N2_comparison.md` (cùng 10-fold CV, có F1 macro & weighted) | ☑ |
| N3 | Thảo luận thiên lệch dữ liệu và giới hạn | báo cáo | Đã tạo khung chương trong `report/main.tex` | ☐ |
| MR | **Hướng mở rộng (bắt buộc ở mức khá):** kiểm tra công bằng theo nhóm | `src/explaintree/eval/fairness.py` | `src/explaintree/eval/fairness.py`, `experiments/results/fairness_adult.csv` | ☑ |

## Sản phẩm và quy trình (R)

| Mã | Yêu cầu | Nơi thực hiện | Bằng chứng | Xong |
|---|---|---|---|---|
| R1 | Lõi tự cài, không import scikit-learn trong `src/` | `src/` | Toàn bộ `src/explaintree/` thuần Python | ☑ |
| R2 | Tách 3 lớp: lõi / API / giao diện | `src/`, `api/`, `web/` | `src/explaintree/`, `api/main.py`, `web/src/App.jsx` | ☑ |
| R3 | Unit ≥ 85% nhánh; đối chứng; Hypothesis; mutation | `tests/` | `pytest` 76 passed (độ phủ dòng và nhánh gộp 96%), chưa chạy `mutmut` | ☐ |
| R4 | README, phiên bản thư viện, tập lệnh tái lập, seed cố định | `README.md`, `experiments/` | `README.md`, `pyproject.toml`, `experiments/run_all.py` | ☑ |
| R5 | Nguồn, giấy phép, ngày truy cập dữ liệu | `data/DATA_SOURCES.md` | `data/DATA_SOURCES.md` (đã tra cứu UCI CC BY 4.0 ngày 2026-12-20) | ☑ |
| R6 | Giao diện, xử lý lỗi nhập, có giải thích | `web/`, `api/` | `api/{main,errors}.py` (4xx tiếng Việt), `tests/unit/test_api_regressions.py`, `web/src/App.jsx` | ☑ |
| R7 | Chạy bằng một lệnh hoặc triển khai demo | `docker-compose.yml`, `Makefile` | `docker-compose.yml`, `Makefile`, `README.md` | ☑ |
| R8 | Đo hiệu năng, profiler, một vòng tối ưu trước/sau | `experiments/` | `experiments/bench_optimization.py`; `experiments/results/{optimization.csv,optimization_profile.txt,machine.txt,R8_optimization.md}` (trung vị, Q1, Q3, cấu hình máy, cây giữ nguyên) | ☑ |
| R9 | CI (test, độ phủ, mypy, Lean) + pull request có người duyệt | `.github/workflows/ci.yml` | Chưa có bằng chứng CI chạy xanh trên GitHub và PR được duyệt | ☐ |

## Hồ sơ nộp

| Mục | Nơi thực hiện | Xong |
|---|---|---|
| Báo cáo PDF 25–40 trang | `report/` | ☐ |
| Mã nguồn gắn thẻ `v1.0` | Git | ☐ |
| Sản phẩm chạy được (địa chỉ hoặc tệp cài đặt) | | ☐ |
| Video demo ≤ 5 phút | | ☐ |
| Slide và bảng phân công có chữ ký | | ☐ |
| Phụ lục khai báo AI | `docs/AI_LOG.md` | ☐ |

## Các giai đoạn

- ☑ GĐ1 Đề cương (`docs/de_cuong.md`, khung thư mục chuẩn, `README.md`)
- ☐ GĐ2 Lõi thuật toán
- ☐ GĐ3 Sản phẩm thử nghiệm
- ☐ GĐ4 Hoàn thiện và bảo vệ
