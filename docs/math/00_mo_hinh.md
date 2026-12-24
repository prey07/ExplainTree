# 00 — Phát biểu hình thức bài toán ExplainTree (M1)

> **Nhãn kết luận (M5):** Đây là mô hình toán học hình thức (định nghĩa và ràng buộc bài toán).

## 1. Dữ liệu vào

- Tập mẫu `D = {(x_i, y_i)}_{i=1}^n`, với `n = |D| ≥ 1`.
- Tập thuộc tính `F = {A_1, …, A_m}` gồm hai loại:
  - **Rời rạc (`categorical`):** `A_j` nhận giá trị trong tập hữu hạn `V_j`.
  - **Liên tục (`numeric`):** `A_j` nhận giá trị trong `ℝ`.
- Tập nhãn lớp hữu hạn `C` (`|C| ≥ 2`); mỗi mẫu có nhãn `y_i ∈ C`.
- Có thể tồn tại ô trống (`None`) trên các thuộc tính `A_j`, được điền bằng `mode` (rời rạc) hoặc `median` (liên tục) tính chỉ trên tập huấn luyện `D_train`.

## 2. Đối tượng toán học: Cây quyết định

Cây quyết định `T` là một cây có gốc, hữu hạn:
- Mỗi **lá** `ℓ` gán một nhãn `label(ℓ) ∈ C` và bộ đếm lớp `class_counts(ℓ)`.
- Mỗi **nút trong** `u` kiểm tra một thuộc tính `A_u ∈ F`:
  - Nếu `A_u` rời rạc: các cạnh ra tương ứng với từng giá trị `v ∈ V_u`.
  - Nếu `A_u` liên tục: có ngưỡng `t_u ∈ ℝ` và hai cạnh ra `"<="` (`A_u ≤ t_u`) và `">"` (`A_u > t_u`).
- Cây `T` định nghĩa một hàm phân lớp `f_T : X → C`. Tập đầu vào được gán nhãn `c` là **hợp rời của các ô** ứng với mọi lá có `label(ℓ) = c`, tức một biểu thức **dạng chuẩn tắc tuyển (DNF)** trên các điều kiện nhánh (giáo trình, mục 1.2.4 và 5.2.2).

## 3. Các bài toán con

1. **Dựng cây (F2):** Tại mỗi nút chứa tập con `D`, chọn phép chia tối đa hóa `IG(D, A)` (ID3) hoặc `GR(D, A)` (C4.5), dưới ràng buộc `depth ≤ max_depth` và `|D_v| ≥ min_samples_leaf`. *(Lưu ý: C4.5 trong ExplainTree là phiên bản đơn giản hóa — dùng `GR = IG / SplitInfo` thuần túy, không lọc `IG ≥ trung bình` của Quinlan, và xử lý giá trị thiếu bằng điền trên tập huấn luyện thay vì chia trọng số phân số).*
2. **Cắt tỉa (F3):** Tìm cây con `T'` của `T` sao cho số nút `|V(T')| ≤ |V(T)|` và độ chính xác trên tập kiểm định `D_val` không giảm: `acc(T', D_val) ≥ acc(T, D_val)`.
3. **Giải thích quy tắc (F4):** Xuất ánh xạ từ mọi lá `ℓ` sang quy tắc `NẾU (∧ điều kiện trên đường đi gốc→ℓ) THÌ lớp = label(ℓ)`.
4. **Phản thực tế tối tiểu (F5):** Cho hồ sơ `x` có `f_T(x) = c_0` và nhãn mục tiêu `c* ≠ c_0`, tìm lá `ℓ` có `label(ℓ) = c*` tối thiểu hóa số thuộc tính phải thay đổi so với `x` để đi tới `ℓ`.
5. **Kiểm tra công bằng (MR):** Với thuộc tính nhạy cảm `G` (không dùng khi huấn luyện `T`) và nhãn dương `c_+`, tính `Δ_DP = max_g P(f_T(x) = c_+ | G = g) − min_g P(f_T(x) = c_+ | G = g)`.
