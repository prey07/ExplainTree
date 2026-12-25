# GIAI_THICH — Module `src/explaintree/explain/` (F4, F5, T4)

## (a) Module này làm gì? (kèm ví dụ đời thường)
- **`rules.py` (F4):** Chuyển một quyết định "âm thầm" của cây thành câu giải thích rõ ràng kiểu **NẾU … THÌ …** (ví dụ: *NẾU thu nhập > 10 VÀ nợ ≤ 0 THÌ duyệt vay*), và xuất toàn bộ cây thành danh sách quy tắc.
- **`counterfactual.py` (F5):** Trả lời câu hỏi **"tôi cần thay đổi ít điều nhất là gì để được duyệt?"** bằng cách duyệt qua các lá mang nhãn mục tiêu và chọn đường đi khác ít thuộc tính nhất so với hồ sơ hiện tại.

## (b) Ví dụ số nhỏ chạy tay từng bước
Giả sử cây có 2 nhánh:
- Nếu `tuoi ≤ 30` và `diem > 7` → `Dau`.
- Nếu `tuoi ≤ 30` và `diem ≤ 7` → `Rot`.
- Nếu `tuoi > 30` → `Dau`.
Với hồ sơ `(tuoi = 25, diem = 6)`:
- **`rules.py`:** dự đoán `Rot` theo quy tắc `NẾU tuoi <= 30 VÀ diem <= 7 THÌ lớp = Rot`.
- **`counterfactual.py`:**
  - Lá `(tuoi ≤ 30, diem > 7)` cần đổi **1** thuộc tính (`diem`).
  - Lá `(tuoi > 30)` cần đổi **1** thuộc tính (`tuoi`).
  - Thuật toán trả về nghiệm tối tiểu `num_changes = 1`.

## (c) 5 câu hỏi giảng viên có thể hỏi & gợi ý trả lời
1. **Tập quy tắc xuất ra có tương đương cây gốc không?** — Có: mỗi lá ứng đúng 1 quy tắc, và mỗi nút rời rạc có thêm 1 quy tắc mặc định "không thuộc {các nhánh}" cho giá trị nút chưa gặp. Các quy tắc rời nhau và phủ hết mọi trường hợp, nên với mọi hồ sơ đủ giá trị, `predict_with_rules(extract_rules(tree), row) == predict_one(tree, row)`.
2. **Vì sao thuật toán phản thực tế cho nghiệm tối tiểu (T4)?** — Vì mọi hồ sơ có nhãn mong muốn đều thỏa một quy tắc trong tập quy tắc, và thuật toán xét hết các quy tắc đó rồi chọn quy tắc mà hồ sơ vi phạm ít thuộc tính nhất.
3. **Nếu một thuộc tính số xuất hiện 2 lần trên đường đi thì đếm mấy lần?** — Các điều kiện trên cùng thuộc tính được gộp thành một khoảng `(lo, hi]`, nên chỉ tính là 1 thuộc tính thay đổi.
4. **Độ phức tạp của tìm phản thực tế là bao nhiêu?** — Duyệt mọi quy tắc (không quá số nút `N`), mỗi quy tắc dài tối đa `d` điều kiện; xem công thức đầy đủ trong `docs/math/01_do_phuc_tap.md`.
5. **Nếu cây chỉ có 1 nhãn duy nhất thì phản thực tế trả gì?** — Trả về `None` vì không có quy tắc nào mang nhãn khác.
