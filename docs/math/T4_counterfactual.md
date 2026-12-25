# T4 — Tính tối tiểu của thuật toán tìm phản thực tế theo tập quy tắc cây

> **Nhãn kết luận (M5):** Tính đúng và tối tiểu của thuật toán là **`[ĐÃ CHỨNG MINH]`**.

---

## 1. Phát biểu

**Giả thiết.**
- Mỗi thuộc tính rời rạc `A` có miền giá trị hữu hạn `V_A` (các giá trị của `A` có trong bảng dữ liệu, tham số `domains`). Mỗi thuộc tính số có miền `ℝ`.
- Hồ sơ `x` đủ giá trị. Ô trống đã được điền như khi huấn luyện, trước khi tìm phản thực tế.
- `f_T(x)` là nhãn `predict_one` trả về. Khi nút rời rạc `u` gặp giá trị không có nhánh, `f_T` trả nhãn đa số của `u`.

Gọi `X` là tập mọi hồ sơ đủ giá trị. Cho `x ∈ X`, `c_0 = f_T(x)` và nhãn mục tiêu `c* ≠ c_0` (hoặc bất kỳ nhãn nào khác `c_0`).

**Định lý.** `find_counterfactual` trả về số thuộc tính phải đổi **nhỏ nhất** trong mọi hồ sơ `x' ∈ X` có `f_T(x') = c*`, và trả `None` khi không có hồ sơ nào như vậy.

---

## 2. Ý tưởng một câu

Tập quy tắc chia toàn bộ `X` thành các ô rời nhau, nên chỉ cần tính số thuộc tính phải đổi để vào từng ô có nhãn mục tiêu rồi lấy ô rẻ nhất.

---

## 3. Chứng minh từng bước

**Bước 1 (Bổ đề: mỗi hồ sơ thỏa đúng một quy tắc, và quy tắc đó cho nhãn `f_T(x)`).**
`extract_rules(T)` sinh một quy tắc cho mỗi lá. Với mỗi nút rời rạc `u` có tập nhánh `K_u`, nó sinh thêm một *quy tắc mặc định* `A_u ∉ K_u` mang nhãn đa số của `u`. Quy nạp theo chiều cao của cây:
- *Cơ sở:* cây là một lá. Quy tắc duy nhất không có điều kiện, nên mọi hồ sơ thỏa nó và nhãn đúng.
- *Bước quy nạp, nút số:* `x[A] ≤ t` hoặc `x[A] > t`, đúng một điều xảy ra. Áp dụng giả thiết quy nạp cho cây con tương ứng.
- *Bước quy nạp, nút rời rạc:* hoặc `x[A] = v` với đúng một `v ∈ K_u`, khi đó áp dụng giả thiết quy nạp cho nhánh `v`; hoặc `x[A] ∉ K_u`, khi đó chỉ quy tắc mặc định của `u` thỏa và nhãn của nó chính là nhãn `f_T` trả về.

**Bước 2 (Chi phí của một quy tắc).** Gom điều kiện của quy tắc `r` theo thuộc tính:
- Thuộc tính số: giao các điều kiện thành khoảng `(lo, hi]`. Nếu `lo ≥ hi` thì `r` không khả thi.
- Thuộc tính rời rạc: mỗi thuộc tính xuất hiện tối đa một lần trên đường đi. Tập giá trị cho phép là `{v}` hoặc `V_A \ K_u`. Nếu `x[A]` không thỏa và tập này rỗng thì `r` không khả thi.

Điều kiện trên các thuộc tính khác nhau độc lập với nhau. Thuộc tính đang thỏa thì giữ nguyên được, thuộc tính đang vi phạm thì buộc phải đổi. Vậy số thuộc tính ít nhất cần đổi để thỏa `r` đúng bằng số thuộc tính `x` đang vi phạm. Đây là `len(changes)`.

**Bước 3 (Tối tiểu toàn cục).** Theo Bước 1, mọi `x'` có `f_T(x') = c*` đều thỏa một quy tắc nhãn `c*`. Theo Bước 2, số thuộc tính khác nhau giữa `x` và `x'` không nhỏ hơn chi phí của quy tắc đó. Thuật toán lấy nhỏ nhất trên **mọi** quy tắc khả thi nhãn `c*`, nên không hồ sơ nào rẻ hơn kết quả trả về, và kết quả đó đạt được. ∎

*(Vì sao cần quy tắc mặc định: nếu chỉ duyệt các lá thì định lý sai. Xem ví dụ 2 ở mục 4.)*

---

## 4. Ví dụ số nhỏ (`[KẾT QUẢ TÍNH TOÁN]`)

**Ví dụ 1 (thuộc tính số).** Xét cây với 3 lá:
- `r_1`: `x ≤ 5 → A`
- `r_2`: `x > 5 VÀ x ≤ 7 → B`
- `r_3`: `x > 7 → A`

Với hồ sơ `x = 2.0` (`c_0 = A`, mục tiêu `B`):
- Chỉ có quy tắc `r_2` mang nhãn `B`.
- Gom khoảng cho `x`: `(5.0, 7.0]`. Vì `2.0 ∉ (5.0, 7.0]`, số thuộc tính cần đổi là `1` (`5.0 < x <= 7.0`).

**Ví dụ 2 (giá trị nút chưa gặp).** Bảng `(A, B, nhãn)`: `(a, x, 1)`, `(c, y, 1)`, `(c, z, 0)`, `(b, z, 1)`.
Cây hỏi `A` trước; nhánh `A = c` hỏi tiếp `B` với hai nhánh `y`, `z` và nhãn đa số `0` (hòa 1–1, chọn nhãn nhỏ hơn).
Hồ sơ `A = a, B = x` có nhãn `1`:
- Lá `A = c, B = z` mang nhãn `0` cần đổi **2** thuộc tính.
- Quy tắc mặc định `A = c, B ∉ {y, z}` mang nhãn `0` chỉ cần đổi **1** thuộc tính (`A`), vì `B = x` đã thỏa.

---

## 5. Độ phức tạp

- **Thời gian xấu nhất:** `O(N · d · v)` với `N` là số nút (số quy tắc không vượt quá `N`), `v` là số giá trị lớn nhất của một thuộc tính rời rạc, và `d` là độ dài tối đa của một quy tắc (độ sâu cây).
- **Bộ nhớ:** `O(N · (d + v))` để lưu tập quy tắc trích xuất.

---

## 6. Liên hệ với code và test

- **Code:** `src/explaintree/explain/counterfactual.py` (`find_counterfactual`, `_changes_for_rule`).
- **Test đối chứng vét cạn:** `tests/bruteforce/test_counterfactual_bruteforce.py` — thử mọi tổ hợp giá trị thuộc tính trên dữ liệu nhỏ và so sánh số thuộc tính thay đổi nhỏ nhất, kèm kiểm tra hồ sơ mẫu thỏa khoảng `(lo, hi]`.
- **Test thuộc tính (Hypothesis):** `tests/property/test_unseen_value_property.py` — trên cây ngẫu nhiên, mỗi hồ sơ thỏa đúng một quy tắc và số thay đổi bằng kết quả vét cạn, kể cả khi hồ sơ có giá trị nút chưa gặp.
- **Test khác:** `tests/property/test_explain_prune_property.py` — kiểm tra tập quy tắc dự đoán giống hệt cây gốc (kể cả ngưỡng cực lớn/nhỏ) và cắt tỉa không làm tăng số nút.
