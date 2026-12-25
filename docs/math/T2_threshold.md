# T2 — Chọn ngưỡng tối ưu cho thuộc tính liên tục

> **Nhãn kết luận (M5):** Mệnh đề ngưỡng tối ưu nằm tại điểm biên và độ phức tạp `O(n log n)` là **`[ĐÃ CHỨNG MINH]`**. Ví dụ số minh họa là **`[KẾT QUẢ TÍNH TOÁN]`**.

---

## 1. Phát biểu

Cho tập mẫu `D` gồm `n = |D|` mẫu, một thuộc tính liên tục `A` nhận các giá trị thực `x_1 ≤ x_2 ≤ … ≤ x_n` (đã sắp xếp tăng dần) và nhãn lớp `y_i ∈ C`. Khi chia nhị phân `D` theo ngưỡng `t ∈ ℝ` thành hai tập con:
- `D_≤(t) = {i ∈ D : A(i) ≤ t}`
- `D_>(t) = {i ∈ D : A(i) > t}`

thì:
1. Giá trị ngưỡng `t*` tối đa hóa độ lợi thông tin `IG(D, A; t)` luôn có thể chọn tại **điểm giữa của hai giá trị liên tiếp khác nhau có nhãn lớp khác nhau** (điểm biên): `t = (v_k + v_{k+1}) / 2`, với `v_k < v_{k+1}` là hai giá trị phân biệt liền kề và tồn tại ít nhất một cặp mẫu ở hai phía có nhãn khác nhau.
2. Thuật toán tìm `t*` chạy trong thời gian **`O(n log n)`** và bộ nhớ **`O(n)`** cho mỗi thuộc tính.

---

## 2. Ý tưởng một câu

Nếu dịch ngưỡng `t` qua một vùng toàn các mẫu cùng nhãn, đường cong entropy trung bình có trọng số là hàm **lõm** theo số lượng mẫu chuyển sang trái, nên cực tiểu của nó (tức cực đại của `IG`) không thể nằm lơ lửng ở giữa mà phải đạt tại hai đầu mút — chính là các điểm biên đổi nhãn.

---

## 3. Chứng minh từng bước

### Bước 1: Chỉ cần xét các điểm giữa hai giá trị phân biệt liên tiếp
- Mọi ngưỡng `t` nằm trong khoảng mở `(v_k, v_{k+1})` giữa hai giá trị phân biệt liên tiếp của `A` đều tạo ra **cùng một phép chia** `(D_≤(t), D_>(t))`.
- Do đó `IG(D, A; t)` là hằng số trên mỗi khoảng `(v_k, v_{k+1})`, nên ta chỉ cần xét các đại diện `t_k = (v_k + v_{k+1}) / 2`.

### Bước 2: Loại bỏ các điểm giữa hai giá trị có cùng toàn bộ nhãn
- Giả sử giữa hai giá trị phân biệt liên tiếp `v_k < v_{k+1}`, **mọi mẫu** có `A = v_k` và **mọi mẫu** có `A = v_{k+1}` đều chỉ mang duy nhất một nhãn lớp `c_0`.
- Xét ba ngưỡng liên tiếp: `t_{k-1} < t_k < t_{k+1}`. Khi chuyển từ `t_{k-1}` sang `t_k` rồi sang `t_{k+1}`, các mẫu được chuyển từ `D_>` sang `D_≤` đều chỉ thuộc lớp `c_0`.
- Đặt `L(t) = |D_≤(t)| · H(D_≤(t)) + |D_>(t)| · H(D_>(t))`. Vì `IG(D, A; t) = H(D) − L(t) / n`, tối đa hóa `IG` tương đương với **tối thiểu hóa `L(t)`**.
- Theo tính chất hàm entropy `-p log2(p)` là hàm **lõm chặt** (xem thêm giáo trình, mục 5.2.3), khi thêm dần các phần tử chỉ thuộc một lớp `c_0` vào `D_≤` (và bớt chính các phần tử đó khỏi `D_>`), hàm `L` theo số phần tử chuyển `m` là hàm **lõm** (lõm theo từng thành phần: tổng của hai hàm lõm vẫn là hàm lõm) — xem Fayyad & Irani (1992), *Machine Learning*, Vol. 8, pp. 87–102 (`report/refs.bib`, mục `fayyad1992`).
- Một hàm lõm trên đoạn `[0, M]` luôn đạt giá trị nhỏ nhất tại một trong hai đầu mút `m = 0` hoặc `m = M`.
- Do đó `L(t_k) ≥ min(L(t_{k-1}), L(t_{k+1}))`, suy ra `IG(D, A; t_k) ≤ max(IG(D, A; t_{k-1}), IG(D, A; t_{k+1}))`. Vì vậy `t_k` không cần xét.

*(Lưu ý về ràng buộc `min_samples_leaf > 1`: Định lý T2 chỉ áp dụng khi **không có ràng buộc** kích thước lá tối thiểu (`min_samples_leaf = 1`). Khi có ràng buộc `min_samples_leaf > 1`, hai đầu mút đổi nhãn của một vùng cùng nhãn có thể bị loại vì không đủ số mẫu tối thiểu, khiến ngưỡng tối ưu trên tập hợp lệ nằm ở một điểm giữa bên trong vùng cùng nhãn đó. Do vậy, trong code, chỉ lọc điểm biên khi `min_samples_leaf == 1`; khi `min_samples_leaf > 1` sẽ xét mọi điểm giữa hai giá trị phân biệt liền kề thỏa `min_samples_leaf`, vẫn giữ độ phức tạp `O(n log n)`.)*

*(Lưu ý về C4.5 / GR: Định lý T2 chỉ chứng minh tính chất điểm biên cho **độ lợi thông tin `IG`**. Khi chạy thuật toán C4.5, ngưỡng tối ưu `t*` của thuộc tính liên tục được chọn bằng cách tối đa hóa **`IG`**, sau đó mới tính **tỷ số độ lợi `GR = IG / SplitInfo`** tại chính ngưỡng `t*` đó để so sánh giữa các thuộc tính. Cách làm này vừa khớp chặt chẽ với chứng minh T2 vừa giữ độ phức tạp `O(n log n)`.)*

---

## 4. Ví dụ số nhỏ (`[KẾT QUẢ TÍNH TOÁN]`)

Xét 5 mẫu với thuộc tính liên tục `A` (thu nhập, triệu đồng) và nhãn `y` (duyệt vay: `Co` / `Khong`):

| Mẫu | `A` | Nhãn `y` |
|---|---|---|
| 1 | 5 | `Khong` |
| 2 | 7 | `Khong` |
| 3 | 10 | `Co` |
| 4 | 12 | `Co` |
| 5 | 15 | `Co` |

- `H(D) = -(2/5)log2(2/5) - (3/5)log2(3/5) ≈ 0.9710`.
- Các điểm giữa giá trị phân biệt: `6.0`, `8.5`, `11.0`, `13.5`.
- Điểm `6.0` (giữa `5: Khong` và `7: Khong`) không đổi nhãn → bỏ qua.
- Điểm `11.0` và `13.5` (giữa các mẫu đều là `Co`) không đổi nhãn → bỏ qua.
- Chỉ có **1 điểm biên đổi nhãn**: `t = (7 + 10) / 2 = 8.5`.
  - Tại `t = 8.5`: `D_≤ = {Khong, Khong}` (`H = 0`), `D_> = {Co, Co, Co}` (`H = 0`).
  - `IG(D, A; 8.5) = 0.9710 - 0 = 0.9710` (đạt tối đa tuyệt đối).

---

## 5. Độ phức tạp

- **Thời gian:**
  1. Đếm số lần xuất hiện của mỗi cặp `(A(i), y_i)`: `O(n)` trung bình (bảng băm). Sắp xếp `u ≤ n` cặp khác nhau theo giá trị: `O(u log u)`, xấu nhất `O(n log n)` khi mọi giá trị khác nhau.
  2. Duyệt tuyến tính một lượt từ trái sang phải, cập nhật bảng đếm lớp `left_counts` và `right_counts` trong `O(|C|)` tại mỗi điểm biên: `O(n · |C|)`. Vì số lớp `|C|` là hằng số nhỏ so với `n`, bước quét tốn `O(n)`.
  - **Tổng thời gian:** **`O(n log n)`** cho mỗi thuộc tính.
- **Bộ nhớ:** **`O(n)`** để lưu mảng đã sắp xếp và bảng đếm lớp.

---

## 6. Liên hệ với code và test

- **Code:** `src/explaintree/data/threshold.py` (hàm `find_candidate_thresholds` và `best_numeric_threshold`).
- **Test đối chứng vét cạn:** `tests/bruteforce/test_threshold_bruteforce.py` — so sánh ngưỡng tối ưu từ `best_numeric_threshold` với việc thử mọi điểm giữa trên dữ liệu nhỏ.
- **Test thuộc tính (Hypothesis):** `tests/property/test_threshold_property.py` — kiểm tra mọi ngưỡng ứng viên sinh ra đều nằm giữa hai giá trị có nhãn khác nhau.
