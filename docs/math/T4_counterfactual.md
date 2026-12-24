# T4 — Tính tối tiểu của thuật toán tìm phản thực tế theo tập quy tắc cây

> **Nhãn kết luận (M5):** Tính đúng và tối tiểu của thuật toán là **`[ĐÃ CHỨNG MINH]`**.

---

## 1. Phát biểu

Cho cây quyết định `T`, một hồ sơ đầu vào `x` với nhãn dự đoán hiện tại `c_0 = f_T(x)`, và một nhãn mục tiêu `c* ≠ c_0` (hoặc bất kỳ nhãn nào khác `c_0`). Định nghĩa chi phí của một quy tắc `r` ứng với lá `ℓ` là **số lượng thuộc tính phân biệt** mà ta buộc phải thay đổi so với `x` để mọi điều kiện trên `r` được thỏa mãn.

Thuật toán `find_counterfactual` duyệt qua toàn bộ quy tắc `extract_rules(T)` có nhãn mục tiêu hợp lệ, tính khoảng khả thi `(lo, hi]` cho từng thuộc tính số và giá trị đích cho từng thuộc tính rời rạc, luôn trả về nghiệm có số thuộc tính phải thay đổi **nhỏ nhất toàn cục** (hoặc `None` nếu không tồn tại lá hợp lệ).

---

## 2. Ý tưởng một câu

Mỗi lá của cây quyết định tương ứng 1-1 với một quy tắc `NẾU … THÌ …` trong `extract_rules(T)`, nên duyệt hết các quy tắc có nhãn mục tiêu và chọn quy tắc mà hồ sơ `x` vi phạm ít thuộc tính nhất sẽ luôn cho nghiệm tối tiểu.

---

## 3. Chứng minh từng bước

1. **Mọi nghiệm hợp lệ đều đi đến một lá trong `extract_rules(T)`:** Một hồ sơ `x'` được phân vào nhãn `c*` bởi cây `T` phải đi từ gốc đến đúng một lá `ℓ` có `label(ℓ) = c*`, tức là thỏa toàn bộ điều kiện trên quy tắc `r_ℓ` tương ứng. Vì vậy chi phí tối tiểu trên toàn không gian thuộc tính chính là chi phí nhỏ nhất trong tập hữu hạn các quy tắc `R* = {r_ℓ ∈ extract_rules(T) : label(r_ℓ) = c*}`.
2. **Gom điều kiện và bất biến khoảng khả thi cho thuộc tính phân biệt:**
   - Với mỗi quy tắc `r ∈ R*`, gom các điều kiện theo tên thuộc tính `A`:
     - Nếu `A` là thuộc tính rời rạc: lấy giá trị đích `v` (mỗi thuộc tính rời rạc xuất hiện tối đa 1 lần trên đường đi gốc → lá). Nếu `x[A] ≠ v`, `A` cần đổi đúng 1 lần.
     - Nếu `A` là thuộc tính số: tích lũy giao các điều kiện thành khoảng `(lo, hi]` với `hi ← min(hi, t)` cho mỗi điều kiện `A ≤ t` và `lo ← max(lo, t)` cho mỗi điều kiện `A > t`.
     - **Bất biến khoảng khả thi:** Nếu `lo ≥ hi`, khoảng `(lo, hi]` rỗng nên quy tắc `r` không khả thi và bị loại. Ngược lại, nếu `x[A] ∉ (lo, hi]`, `A` cần đổi đúng 1 lần (vào khoảng `(lo, hi]`).
3. **Tính tối tiểu toàn cục:** Vì thuật toán xét **tất cả** các quy tắc khả thi trong `R*` và giữ quy tắc có `len(changes)` nhỏ nhất, kết quả trả về chắc chắn đạt cực tiểu toàn cục theo số thuộc tính thay đổi.

---

## 4. Ví dụ số nhỏ (`[KẾT QUẢ TÍNH TOÁN]`)

Xét cây với 3 lá:
- `r_1`: `x ≤ 5 → A`
- `r_2`: `x > 5 VÀ x ≤ 7 → B`
- `r_3`: `x > 7 → A`

Với hồ sơ `x = 2.0` (`c_0 = A`, mục tiêu `B`):
- Chỉ có quy tắc `r_2` mang nhãn `B`.
- Gom khoảng cho `x`: `(5.0, 7.0]`. Vì `2.0 ∉ (5.0, 7.0]`, số thuộc tính cần đổi là `1` (`5.0 < x <= 7.0`).

---

## 5. Độ phức tạp

- **Thời gian xấu nhất:** `O(L · d)` với `L` là số lá (`|extract_rules(T)| = L`) và `d` là độ dài tối đa của một quy tắc (độ sâu cây).
- **Bộ nhớ:** `O(L · d)` để lưu tập quy tắc trích xuất.

---

## 6. Liên hệ với code và test

- **Code:** `src/explaintree/explain/counterfactual.py` (`find_counterfactual`, `_changes_for_rule`).
- **Test đối chứng vét cạn:** `tests/bruteforce/test_counterfactual_bruteforce.py` — thử mọi tổ hợp giá trị thuộc tính trên dữ liệu nhỏ và so sánh số thuộc tính thay đổi nhỏ nhất, kèm kiểm tra hồ sơ mẫu thỏa khoảng `(lo, hi]`.
- **Test thuộc tính (Hypothesis):** `tests/property/test_explain_prune_property.py` — kiểm tra tập quy tắc dự đoán giống hệt cây gốc (kể cả ngưỡng cực lớn/nhỏ) và cắt tỉa không làm tăng số nút.
