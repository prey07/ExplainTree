# Đề cương Bài tập lớn — Đề tài 32: ExplainTree

**Môn học:** Toán rời rạc — Trường Đại học Việt Nhật, ĐHQGHN  
**Giai đoạn:** GĐ1 (Đề cương)  
**Ngày lập:** 2026-12-20

---

## 1. Phát biểu bài toán

Trong các bài toán ra quyết định có ảnh hưởng đến con người (như xét duyệt tín dụng, tư vấn học tập, phân loại hồ sơ), mô hình học máy không chỉ cần dự đoán đúng mà còn phải **giải thích được lý do** cho từng quyết định và chỉ ra cách thay đổi kết quả nếu cần.

**ExplainTree** giải quyết bài toán xây dựng ứng dụng web hỗ trợ quyết định dựa trên cây quyết định có khả năng giải thích:
- **Đầu vào:** Tập dữ liệu bảng `D` (tệp CSV) gồm các thuộc tính rời rạc hoặc liên tục, có thể chứa giá trị thiếu, và một cột nhãn lớp mục tiêu.
- **Đầu ra:**
  1. Cây quyết định (dựng bằng ID3 hoặc C4.5, có tham số `max_depth`, `min_samples_leaf`) và phiên bản đã cắt tỉa.
  2. Giải thích cho từng mẫu: đường đi quyết định, quy tắc dạng `NẾU … THÌ …`, và tập quy tắc tương đương toàn bộ cây.
  3. Phản thực tế tối tiểu: tập ít thuộc tính nhất cần thay đổi để đổi nhãn dự đoán của một hồ sơ.
  4. Báo cáo đánh giá (accuracy, F1 qua kiểm chứng chéo 10 lần) và kiểm toán công bằng theo nhóm trên thuộc tính nhạy cảm.

---

## 2. Mô hình toán sơ bộ và các định lý cần chứng minh

Sử dụng thống nhất ký hiệu:
- `D`: tập mẫu, `|D|`: số mẫu, `A`: thuộc tính, `v`: giá trị của `A`, `D_v`: tập con các mẫu có `A = v`, `c`: nhãn lớp, `p_c`: tỷ lệ mẫu thuộc lớp `c` trong `D`.
- **Entropy:** `H(D) = − Σ_c p_c · log2(p_c)`, quy ước `0 · log2(0) = 0`.
- **Độ lợi thông tin (ID3):** `IG(D, A) = H(D) − Σ_v (|D_v| / |D|) · H(D_v)`.
- **Tỷ số độ lợi (C4.5):** `SplitInfo(D, A) = − Σ_v (|D_v| / |D|) · log2(|D_v| / |D|)` và `GR(D, A) = IG(D, A) / SplitInfo(D, A)`.
- Cây quyết định biểu diễn hàm phân lớp `f` như hợp rời của các ô ứng với các lá mang nhãn `c` (dạng chuẩn tắc tuyển trên các điều kiện ngưỡng).

**Các định lý sẽ chứng minh (T1–T4) và hình thức hóa (M6):**
- **T1:** `IG(D, A) ≥ 0` (theo tính lõm của entropy / bất đẳng thức Jensen) và đẳng thức xảy ra khi `A` độc lập với nhãn trên `D`.
- **T2:** Ngưỡng tối ưu cho thuộc tính liên tục chỉ cần xét trung điểm giữa hai giá trị liên tiếp có nhãn khác nhau; độ phức tạp `O(n log n)` mỗi thuộc tính.
- **T3:** Mọi hàm Boole `n` biến đều biểu diễn được bằng cây quyết định, và tồn tại hàm cần `2ⁿ` lá (hàm chẵn lẻ — cận dưới M7).
- **T4:** Thuật toán tìm phản thực tế bằng duyệt cây cho kết quả tối tiểu theo số thuộc tính phải thay đổi.
- **Lean 4 (M6):** Tạm dự kiến hình thức hóa **T3 (phần tồn tại)**: *"mọi hàm Boole n biến có cây quyết định"*. Nhóm sẽ hỏi ý kiến giảng viên để chốt trước khi triển khai ở GĐ2.

---

## 3. Kiến trúc phần mềm (3 lớp tách biệt)

1. **Lõi thuật toán (`src/explaintree/` — Python thuần):**
   - `data/`: đọc CSV, kiểu cột, điền giá trị thiếu (tính trên tập huấn luyện để tránh rò rỉ dữ liệu), chọn ngưỡng (F1).
   - `tree/`: cấu trúc `Node` chuẩn, entropy, IG, GR, ID3, C4.5 (F2).
   - `prune/`: cắt tỉa giảm lỗi và/hoặc chi phí–độ phức tạp (F3).
   - `explain/`: trích quy tắc `NẾU … THÌ …` (`rules.py`, F4) và phản thực tế (`counterfactual.py`, F5).
   - `eval/`: kiểm chứng chéo 10 lần, accuracy, F1, kiểm tra công bằng theo nhóm (`fairness.py`).
   - *Nguyên tắc:* Cấm import `scikit-learn` hay thư viện học máy trong `src/`.
2. **Lớp dịch vụ (`api/` — FastAPI):**
   - Cung cấp 7 endpoint cố định (`/datasets`, `/trees`, `/trees/{id}/prune`, `/trees/{id}/predict`, `/trees/{id}/rules`, `/trees/{id}/counterfactual`, `/health`), xử lý lỗi nhập liệu trả mã 4xx bằng tiếng Việt.
3. **Lớp giao diện (`web/` — React tiếng Việt):**
   - Giao diện sạch, đơn giản, tiếng Việt (nhóm sẽ bổ sung mẫu vào `docs/ui/` sau).
   - Chạy cục bộ bằng một lệnh (`docker compose up` hoặc `make run`).

---

## 4. Kế hoạch dữ liệu và thực nghiệm

- **3 bộ dữ liệu công khai (UCI, giấy phép CC BY 4.0):**
  1. **Adult (Census Income):** 48.842 dòng, 14 thuộc tính hỗn hợp (số + rời rạc), có giá trị thiếu. Dùng thêm cho **hướng mở rộng kiểm tra công bằng theo nhóm** với thuộc tính nhạy cảm `sex` và `race` (chỉ dùng để kiểm toán, không đưa vào huấn luyện dự đoán).
  2. **Mushroom:** 8.124 dòng, 22 thuộc tính rời rạc, có giá trị thiếu.
  3. **Credit Approval:** 690 dòng, 15 thuộc tính hỗn hợp (số + rời rạc, đã ẩn danh `A1`–`A15`), có giá trị thiếu (không phải bản Statlog Australian).
- **Thực nghiệm (N1–N3, R8):**
  - Kiểm chứng chéo 10 lần đo accuracy và F1 trên cả 3 bộ dữ liệu.
  - Đối chứng với `DecisionTreeClassifier` của `scikit-learn` và giải thích khác biệt quan sát được.
  - Đo hiệu năng bằng `cProfile`, báo cáo trung vị và khoảng tứ phân vị, thực hiện ít nhất một vòng tối ưu có số liệu trước/sau.
  - Thảo luận thiên lệch dữ liệu và giới hạn ứng dụng khi quyết định liên quan đến con người.

---

## 5. Bảng phân công thành viên

| Thành viên | Nhiệm vụ chính | Mã yêu cầu liên quan |
|---|---|---|
| **Quang** | Dựng cây ID3/C4.5, cắt tỉa cây, chứng minh T1, tìm mẫu giao diện | F2, F3, T1, `docs/ui/` |
| **Quang & Thanh Lan** | Phản thực tế, chứng minh T3, T4, hình thức hóa Lean 4 (khi được giảng viên duyệt) | F5, T3, T4, M6 (`lean/`) |
| **Hà Thu** | Đọc/xử lý dữ liệu CSV & ngưỡng, chứng minh T2, backend FastAPI, thực nghiệm N1–N3, ghép báo cáo LaTeX | F1, T2, `api/`, N1–N3, `report/` |
| **Quỳnh Anh** | Giải thích quy tắc NẾU–THÌ, giao diện React, CI GitHub Actions, Docker, video demo, slide bảo vệ | F4, `web/`, R7, R9, hồ sơ bảo vệ |

---

## 6. Kế hoạch kiểm thử và báo cáo

- **Kiểm thử (R3):** Unit test đạt độ phủ nhánh ≥ 85% trên `src/explaintree/`; test đối chứng vét cạn (`tests/bruteforce/`); test thuộc tính với `Hypothesis` (`tests/property/`); mutation testing trên tối thiểu 1 module lõi; kiểm tra kiểu tĩnh `mypy` và linter `ruff`.
- **Báo cáo (LaTeX, 25–40 trang):** Dùng dàn ý mặc định trong `AGENTS.md` (sẽ cập nhật nếu nhóm bổ sung `docs/PHU_LUC_A.md`). Mọi bảng số liệu sinh tự động từ `experiments/results/`, kèm phụ lục `docs/AI_LOG.md` và `GIAI_THICH.md` cho từng module phục vụ vấn đáp.
