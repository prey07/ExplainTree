# T3 — Biểu diễn hàm Boole bằng cây quyết định và cận dưới `2ⁿ` lá (M7)

> **Nhãn kết luận (M5):** Cả hai phần (tồn tại cây quyết định và cận dưới `2ⁿ` lá cho hàm chẵn lẻ) là **`[ĐÃ CHỨNG MINH]`**. Phần tồn tại là ứng viên tạm dự kiến cho **Lean 4 (M6)** (chờ giảng viên duyệt).

---

## 1. Phát biểu

Cho hàm Boole `f : {0, 1}^n → {0, 1}` phụ thuộc vào `n ≥ 0` biến Boole `x_1, …, x_n`.
1. **Phần tồn tại:** Mọi hàm Boole `n` biến đều biểu diễn được bằng một cây quyết định nhị phân có độ sâu tối đa `n` và số lá tối đa **`2ⁿ`**.
2. **Phần cận dưới (M7):** Tồn tại hàm Boole `n` biến mà **mọi** cây quyết định biểu diễn nó đều phải có ít nhất **`2ⁿ` lá** — ví dụ hàm chẵn lẻ (parity):
   `Parity_n(x_1, …, x_n) = x_1 ⊕ x_2 ⊕ … ⊕ x_n`.

---

## 2. Ý tưởng một câu

Có thể dựng cây bằng cách lần lượt hỏi từng biến `x_1, x_2, …, x_n` (quy nạp theo `n`), và với hàm chẵn lẻ thì hai tổ hợp biến khác nhau bất kỳ đều không thể nằm chung một lá mà vẫn giữ đúng giá trị hàm.

---

## 3. Chứng minh từng bước

### Phần 1: Tồn tại (quy nạp theo `n`)
- **Cơ sở (`n = 0`):** Hàm Boole 0 biến là một hằng số `c ∈ {0, 1}`. Cây chỉ gồm duy nhất 1 lá mang nhãn `c`, có `2^0 = 1` lá và độ sâu `0`.
- **Bước quy nạp:** Giả sử mọi hàm Boole `k` biến đều có cây quyết định với độ sâu `≤ k` và số lá `≤ 2^k`. Xét hàm `f` có `k + 1` biến `x_1, …, x_{k+1}`. Đặt:
  - `f_0(x_2, …, x_{k+1}) = f(0, x_2, …, x_{k+1})`
  - `f_1(x_2, …, x_{k+1}) = f(1, x_2, …, x_{k+1})`
  Theo giả thiết quy nạp, `f_0` có cây `T_0` và `f_1` có cây `T_1`, mỗi cây sâu `≤ k` và có `≤ 2^k` lá.
  Dựng cây `T` có nút gốc hỏi biến `x_1`, nhánh `0` nối vào `T_0`, nhánh `1` nối vào `T_1`.
  - Với mọi đầu vào `(b, x_2, …, x_{k+1})`, `T` đi sang `T_b` và trả `f_b(x_2, …, x_{k+1}) = f(b, x_2, …, x_{k+1})`.
  - Độ sâu của `T` là `1 + max(depth(T_0), depth(T_1)) ≤ k + 1`.
  - Số lá của `T` là `leaves(T_0) + leaves(T_1) ≤ 2^k + 2^k = 2^{k+1}`.

### Phần 2: Cận dưới `2ⁿ` lá cho hàm chẵn lẻ (M7)
Giả sử phản chứng có một cây quyết định `T` biểu diễn `Parity_n` nhưng có **ít hơn `2ⁿ` lá**.
- Vì có tất cả `2ⁿ` đầu vào khác nhau trong `{0, 1}^n`, theo **nguyên lý chuồng bồ câu**, phải tồn tại một lá `ℓ` chứa ít nhất **hai đầu vào phân biệt** `u ≠ v`.
- Vì `u ≠ v`, tồn tại ít nhất một chỉ số `i` mà `u_i ≠ v_i`.
- Do `u` và `v` cùng đi đến lá `ℓ`, biến `x_i` **không thể** bị hỏi trên đường đi từ gốc tới `ℓ` (nếu bị hỏi, `u` và `v` đã rẽ sang hai nhánh khác nhau).
- Xét đầu vào `w` thu được từ `u` bằng cách chỉ lật bit `x_i` thành `v_i`.
  - Vì `x_i` không được hỏi trên đường đi tới `ℓ`, `w` cũng đi tới chính lá `ℓ`, nên `T(w) = T(u)`.
  - Nhưng vì lật đúng 1 bit, `Parity_n(w) = 1 − Parity_n(u) ≠ Parity_n(u)`.
- Mâu thuẫn! Vậy mọi cây quyết định biểu diễn `Parity_n` đều phải có ít nhất **`2ⁿ` lá**.

---

## 4. Ví dụ số nhỏ (`[KẾT QUẢ TÍNH TOÁN]`)

Với `n = 2`, hàm `XOR(x_1, x_2)`:
- `(0, 0) → 0`, `(0, 1) → 1`, `(1, 0) → 1`, `(1, 1) → 0`.
- Mọi cây quyết định đúng đều phải có **ít nhất `2^2 = 4` lá**.

---

## 5. Độ phức tạp

- Dựng cây đầy đủ cho hàm Boole `n` biến từ bảng chân trị kích thước `2ⁿ` tốn thời gian và bộ nhớ `O(2ⁿ)`.
- Cận dưới `2ⁿ` chứng tỏ với một số hàm (như parity), không có thuật toán nào có thể nén cây xuống kích thước đa thức theo `n` (kết quả M7).

---

## 6. Liên hệ với code và test

- **Lean 4 (M6):** `lean/BooleanTree.lean` mới hình thức hóa và chứng minh **phần tồn tại** (`exists_decision_tree`, kèm cận trên `leaves ≤ 2^n`, không dùng `sorry`); phần cận dưới `2ⁿ` lá cho hàm chẵn lẻ hiện mới chứng minh trên giấy ở mục 3, chưa hình thức hóa trong Lean 4.
- **Code & Test:** Tham lam theo `IG` mặc định (`allow_zero_gain=False`) sẽ dừng ở 1 lá trên hàm chẵn lẻ vì mọi thuộc tính ở gốc đều có `IG = 0`. Khi bật `allow_zero_gain=True` trong `build_tree`, cây thu được có đúng `2ⁿ` lá (`tests/unit/test_bug_repros.py` với `n = 3, 4`).
