# N2 — So sánh ExplainTree với `DecisionTreeClassifier` (scikit-learn)

> **Nhãn kết luận (M5):** Bảng số liệu sinh trực tiếp từ `experiments/results/summary.csv` là **`[KẾT QUẢ TÍNH TOÁN]`**. Các nhận định nguyên nhân chưa chạy thử nghiệm tách riêng từng yếu tố được gắn nhãn **`[NHẬN ĐỊNH CẦN KIỂM CHỨNG]`**.

## 1. Thiết lập thực nghiệm

- Chạy trên **đúng cùng 10 fold** (`k = 10`, `seed = 42`), cùng bước điền giá trị thiếu (`fit_imputer` trên từng fold huấn luyện, áp dụng cho fold kiểm tra để tránh rò rỉ dữ liệu).
- **ExplainTree:** `criterion = "id3"`, `max_depth = 8`, `min_samples_leaf = 1`.
- **scikit-learn:** `DecisionTreeClassifier(criterion="entropy", max_depth=8, random_state=42)`. Với các cột rời rạc, mã hóa số nguyên (`vocab`) được học bên trong từng fold huấn luyện; giá trị chưa gặp ở fold kiểm tra được gán `-1.0`.

## 2. Bảng kết quả (`experiments/results/summary.csv`)

| Bộ dữ liệu | Số dòng | ExplainTree Acc | ExplainTree F1-macro | ExplainTree F1-weighted | sklearn Acc | sklearn F1-macro | sklearn F1-weighted |
|---|---:|---:|---:|---:|---:|---:|---:|
| `credit_approval` | 690 | `0.7986` | `0.7906` | `0.7989` | `0.8174` | `0.8112` | `0.8179` |
| `mushroom` | 8.124 | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `1.0000` |
| `adult` (mẫu, `seed=42`) | 2.000 | `0.7915` | `0.7100` | `0.7897` | `0.8195` | `0.7337` | `0.8116` |

## 3. Giải thích các khác biệt quan sát được

1. **`mushroom` (khớp hoàn toàn `1.0000` ở cả Acc, F1-macro và F1-weighted):**
   - Bộ dữ liệu gồm 22 thuộc tính rời rạc có khả năng phân tách rất mạnh hai lớp ăn được/độc trong độ sâu `≤ 8`, nên cả hai cách cài đặt đều đạt kết quả tuyệt đối trên 10 fold.
2. **`credit_approval` (sklearn cao hơn `+0.0188` Acc, `+0.0206` F1-macro, `+0.0190` F1-weighted) và `adult` (sklearn cao hơn `+0.0280` Acc, `+0.0237` F1-macro, `+0.0219` F1-weighted):**
   - **Cách chia nhánh khác nhau (đã biết từ mã nguồn):** ExplainTree (ID3) chia **nhiều nhánh** theo từng giá trị của thuộc tính rời rạc (ví dụ `native-country`, `occupation` ở `adult`, hoặc các cột rời rạc nhiều giá trị ở `credit_approval`). Khi chia nhiều nhánh ở độ sâu `≤ 8`, mỗi nhánh con nhanh chóng còn rất ít mẫu (dễ dẫn tới phân mảnh dữ liệu và trả về `majority_label` khi gặp giá trị chưa thấy ở fold kiểm tra). Ngược lại, `DecisionTreeClassifier` của scikit-learn luôn chia **nhị phân** (CART) trên các biến đã mã hóa số nguyên, nên phân nhánh gọn hơn và không bỏ phí mẫu vào nhiều nhánh nhỏ.
   - **Cách xử lý giá trị rời rạc chưa gặp (đã biết từ mã nguồn):** Ở ExplainTree, khi dự đoán gặp giá trị rời rạc chưa xuất hiện trong fold huấn luyện, mô hình dừng lại sớm và trả về nhãn đa số của nút hiện tại. Trong scikit-learn, giá trị chưa gặp được gán `-1.0` nên đi vào nhánh `<=` của nút số tương ứng.
   - **`[NHẬN ĐỊNH CẦN KIỂM CHỨNG]`:** Cần thêm thực nghiệm đối chứng với `OneHotEncoder` cho scikit-learn và so sánh giữa `id3` vs `c45` (vốn phạt các thuộc tính rời rạc quá nhiều giá trị) để tách bạch chính xác mức đóng góp của từng khác biệt lên độ chính xác.
3. **Điểm F1-macro thấp hơn accuracy rõ rệt trên `adult` ở cả hai mô hình** (`0.7100` vs `0.7915` ở ExplainTree; `0.7337` vs `0.8195` ở scikit-learn):
   - Do phân bố lớp mất cân bằng (lớp `>50K` là lớp thiểu số), cả hai mô hình đều dự đoán lớp đa số tốt hơn lớp thiểu số, khiến `F1-macro` thấp hơn `F1-weighted` và `accuracy`.
