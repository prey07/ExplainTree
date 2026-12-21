# T4 — Tính tối tiểu của thuật toán tìm phản thực tế bằng duyệt cây

> **Nhãn kết luận (M5):** Tính đúng và tối tiểu của thuật toán là **`[ĐÃ CHỨNG MINH]`**.

---

## 1. Phát biểu

Cho cây quyết định `T`, một hồ sơ đầu vào `x` với nhãn dự đoán hiện tại `c_0 = f_T(x)`, và một nhãn mục tiêu `c* ≠ c_0` (hoặc bất kỳ nhãn nào khác `c_0`). Định nghĩa chi phí của một lá `ℓ` mang nhãn hợp lệ là **số lượng thuộc tính phân biệt** mà ta buộc phải thay đổi so với `x` để đường đi gốc → `ℓ` được thỏa mãn.

Thuật toán duyệt cây có nhánh cận (`find_counterfactual`) luôn trả về lá có chi phí **nhỏ nhất toàn cục** (hoặc `None` nếu không tồn tại lá nào mang nhãn mục tiêu).

---

## 2. Ý tưởng một câu

Thuật toán xét qua mọi đường đi từ gốc tới lá mang nhãn mục tiêu và chỉ cắt bỏ một nhánh con khi số thuộc tính đã phải thay đổi ở nút hiện tại đã **không thể nhỏ hơn** kỷ lục tốt nhất từng tìm được.

---

## 3. Chứng minh từng bước

1. **Mọi nghiệm hợp lệ đều ứng với ít nhất một lá:** Một hồ sơ `x'` được phân vào nhãn `c*` bởi cây `T` phải đi đến một lá `ℓ` có `label(ℓ) = c*`. Vì vậy chi phí tối tiểu trên toàn không gian thuộc tính chính là chi phí nhỏ nhất trong tập hữu hạn các lá `L* = {ℓ ∈ T : label(ℓ) = c*}`.
2. **Bất biến của tập khoảng khả thi `intervals` và tập thuộc tính đã đổi `changed`:**
   - Khi đi dọc đường đi gốc → `u`, thuật toán duy trì ánh xạ `intervals[A] = (lo, hi]` cho mọi thuộc tính số đã gặp (ban đầu `(-∞, +∞)`):
     - Rẽ nhánh `A ≤ t` cập nhật `hi ← min(hi, t)`; rẽ nhánh `A > t` cập nhật `lo ← max(lo, t)`.
     - **Bất biến khoảng khả thi:** Nếu `lo ≥ hi`, khoảng `(lo, hi]` rỗng (không tồn tại số thực nào thỏa cả hai điều kiện) → cắt bỏ ngay nhánh con đó vì không khả thi.
   - Tại nút `u` kiểm tra thuộc tính `A_u`:
     - Với thuộc tính số: kiểm tra giá trị gốc `x[A_u]` có nằm trong khoảng tích lũy `(lo, hi]` hay không. Nếu nằm trong khoảng thì không cần đổi `A_u`; nếu không nằm trong khoảng thì `A_u` bắt buộc nằm trong `changed` kèm mô tả đầy đủ khoảng `(lo, hi]`.
     - Với thuộc tính rời rạc: nếu `x[A_u] ≠ v` thì `A_u` bắt buộc nằm trong `changed`.
   - Vì `changed` lưu theo tên thuộc tính, mỗi thuộc tính chỉ bị đếm **tối đa 1 lần** dù xuất hiện ở nhiều nút số liên tiếp trên cùng đường đi, và nghiệm trả về luôn bảo đảm có ít nhất một hồ sơ thực thỏa mãn khoảng `(lo, hi]` để đi đúng tới lá mục tiêu.
3. **Tính đúng của điều kiện nhánh cận:**
   - Khi đi xuống sâu hơn trong cây con, tập `changed` chỉ có thể **giữ nguyên hoặc thêm phần tử** (đơn điệu không giảm: `|changed(con)| ≥ |changed(cha)|`).
   - Do đó, nếu `|changed(u)| ≥ |changed(best)|` thì mọi lá nằm dưới `u` đều có chi phí `≥ |changed(best)|`, không thể cải thiện kỷ lục hiện tại. Cắt bỏ cây con `u` là **an toàn tuyệt đối** (không mất nghiệm tối tiểu).
4. **Kết thúc và tối ưu:** Cây hữu hạn nên thuật toán luôn kết thúc; khi kết thúc, `best` chứa một lá có số thuộc tính thay đổi nhỏ nhất trong `L*`.

---

## 4. Ví dụ số nhỏ (`[KẾT QUẢ TÍNH TOÁN]`)

Xét cây với 3 lá:
- `A = 0, B = 0 → Khong`
- `A = 0, B = 1 → Co`
- `A = 1 → Co`

Với hồ sơ `x = (A = 0, B = 0)` (`c_0 = Khong`):
- Đi tới lá `A = 0, B = 1` (`Co`): cần đổi `{B}` (1 thuộc tính).
- Đi tới lá `A = 1` (`Co`): cần đổi `{A}` (1 thuộc tính).
- Thuật toán trả về `num_changes = 1` — đạt giá trị tối tiểu.

---

## 5. Độ phức tạp

- **Thời gian xấu nhất:** `O(L · d)` với `L` là số lá, `d` là độ sâu cây.
- **Bộ nhớ:** `O(d)` cho ngăn xếp đệ quy và từ điển `changed`.

---

## 6. Liên hệ với code và test

- **Code:** `src/explaintree/explain/counterfactual.py` (`find_counterfactual`).
- **Test đối chứng vét cạn:** `tests/bruteforce/test_counterfactual_bruteforce.py` — thử mọi tổ hợp giá trị thuộc tính trên dữ liệu nhỏ và so sánh số thuộc tính thay đổi nhỏ nhất.
- **Test thuộc tính (Hypothesis):** `tests/property/test_explain_prune_property.py` — kiểm tra tập quy tắc dự đoán giống hệt cây gốc (kể cả ngưỡng cực lớn/nhỏ) và cắt tỉa không làm tăng số nút; kết hợp `tests/bruteforce/test_counterfactual_bruteforce.py` kiểm chứng sinh hồ sơ mẫu thỏa khoảng `(lo, hi]` cho kết quả đúng nhãn mục tiêu và số thuộc tính đổi bằng tối tiểu vét cạn.
