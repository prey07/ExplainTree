# T1 — Độ lợi thông tin không âm và điều kiện đẳng thức

> **Nhãn kết luận (M5):** Mệnh đề `IG(D, A) ≥ 0` và điều kiện xảy ra đẳng thức là **`[ĐÃ CHỨNG MINH]`**. Ví dụ số minh họa là **`[KẾT QUẢ TÍNH TOÁN]`**.

---

## 1. Phát biểu

Cho tập mẫu `D` khác rỗng gồm `n = |D|` mẫu, mỗi mẫu có một nhãn lớp `c ∈ C` và một thuộc tính `A` nhận các giá trị phân biệt `v ∈ V` (chia `D` thành các tập con không rỗng đôi một rời nhau `D_v = {x ∈ D : A(x) = v}`).

Khi đó:
1. **`IG(D, A) ≥ 0`**, trong đó `IG(D, A) = H(D) − Σ_v (|D_v| / |D|) · H(D_v)`.
2. **Đẳng thức `IG(D, A) = 0` xảy ra khi và chỉ khi** với mọi giá trị `v ∈ V` và mọi lớp `c ∈ C`:
   `p(c | A = v) = p(c)`, tức là **thuộc tính `A` độc lập với nhãn lớp trên `D`**.

---

## 2. Ý tưởng một câu

Trung bình có trọng số của độ hỗn loạn sau khi chia nhánh không thể lớn hơn độ hỗn loạn ban đầu, vì hàm `f(t) = -t log2(t)` là hàm lõm chặt nên việc gộp các phân phối xác suất lại luôn làm độ không chắc chắn tăng lên hoặc giữ nguyên.

---

## 3. Chứng minh từng bước

### Cách 1: Dùng bất đẳng thức Jensen (tính lõm chặt của entropy)
1. Xét hàm `f(t) = −t · log2(t)` trên `[0, 1]` (quy ước `f(0) = 0`).
2. Với `t ∈ (0, 1)`, ta có:
   - `f'(t) = −(log2(t) + 1 / ln 2)`
   - `f''(t) = −1 / (t · ln 2) < 0`
   nên `f(t)` là hàm **lõm chặt** trên `[0, 1]` (giáo trình, mục 5.2.3).
3. Với mỗi giá trị `v ∈ V`, đặt trọng số `w_v = |D_v| / |D| > 0`, ta có `Σ_v w_v = 1`.
4. Với mỗi lớp `c ∈ C`, tỷ lệ lớp `c` trên toàn tập `D` chính là trung bình có trọng số của tỷ lệ lớp `c` trên từng nhánh `D_v`:
   `p_c = Σ_v w_v · p_{c|v}`.
5. Áp dụng **bất đẳng thức Jensen** cho hàm lõm chặt `f` (với mọi `w_v > 0, Σ_v w_v = 1`):
   `f(p_c) = f(Σ_v w_v · p_{c|v}) ≥ Σ_v w_v · f(p_{c|v})`.
6. Cộng hai vế theo mọi lớp `c ∈ C`:
   `H(D) = Σ_c f(p_c) ≥ Σ_c Σ_v w_v · f(p_{c|v}) = Σ_v w_v · (Σ_c f(p_{c|v})) = Σ_v w_v · H(D_v)`.
7. Chuyển vế:
   `IG(D, A) = H(D) − Σ_v w_v · H(D_v) ≥ 0`.

### Điều kiện xảy ra đẳng thức
Vì `f` là **lõm chặt** và mọi `w_v > 0`, dấu bằng ở bước 5 xảy ra với mọi `c ∈ C` **khi và chỉ khi** với từng `c`, mọi giá trị `p_{c|v}` đều bằng nhau với mọi `v ∈ V`. Khi đó giá trị chung đó phải bằng `Σ_v w_v · p_{c|v} = p_c`. Điều này tương đương với:
`p(c | A = v) = p(c)` với mọi `v ∈ V, c ∈ C`, tức `A` độc lập với nhãn lớp trên `D`.

*(Lưu ý: Khi `D` được phân hoạch bằng ngưỡng nhị phân trên thuộc tính liên tục, kết luận vẫn giữ nguyên hoàn toàn vì hai nhánh `D_≤` và `D_>` tạo thành một phân hoạch hợp lệ của `D`.)*

---

## 4. Ví dụ số nhỏ (`[KẾT QUẢ TÍNH TOÁN]`)

Xét tập `D` gồm 4 mẫu (2 mẫu lớp `Co`, 2 mẫu lớp `Khong`), nên `H(D) = 1.0`.

- **Trường hợp 1 (Độc lập — `IG = 0`):** Thuộc tính `A` chia thành `D_1 = {Co, Khong}` và `D_2 = {Co, Khong}`.
  - `H(D_1) = 1.0`, `H(D_2) = 1.0`.
  - `IG(D, A) = 1.0 − (0.5 · 1.0 + 0.5 · 1.0) = 0.0`.
  - Kiểm tra: `p(Co | A = 1) = p(Co | A = 2) = p(Co) = 0.5` → độc lập.
- **Trường hợp 2 (Phụ thuộc — `IG > 0`):** Thuộc tính `B` chia thành `D_1 = {Co, Co}` và `D_2 = {Khong, Khong}`.
  - `H(D_1) = 0.0`, `H(D_2) = 0.0`.
  - `IG(D, B) = 1.0 − (0.5 · 0.0 + 0.5 · 0.0) = 1.0 > 0`.

---

## 5. Độ phức tạp

- Tính `H(D)` trên `n` mẫu: **`O(n)`** thời gian, **`O(|C|)`** bộ nhớ.
- Tính `IG(D, A)` và `GR(D, A)` cho một thuộc tính rời rạc `A` có `|V|` giá trị: **`O(n)`** thời gian, **`O(|V| · |C|)`** bộ nhớ.

---

## 6. Liên hệ với code và test

- **Code:** `src/explaintree/tree/metrics.py` (`entropy`, `information_gain`, `split_info`, `gain_ratio`).
- **Test đơn vị:** `tests/unit/test_tree.py` — kiểm tra các trường hợp biên và ví dụ số ở trên.
- **Test thuộc tính (Hypothesis):** `tests/property/test_ig_property.py` — sinh ngẫu nhiên nhiều bảng phân hoạch để kiểm chứng `IG(D, A) ≥ 0` và `IG = 0` khi phân phối nhãn giống hệt nhau trên mọi nhánh.
