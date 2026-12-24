# N2 — So sánh ExplainTree (ID3 & C4.5) với `DecisionTreeClassifier` (scikit-learn)

> **Nhãn kết luận (M5):** Bảng số liệu sinh trực tiếp từ `experiments/results/summary.csv` là **`[KẾT QUẢ TÍNH TOÁN]`**. Các nhận định nguyên nhân chưa tách thử nghiệm riêng được gắn nhãn **`[NHẬN ĐỊNH CẦN KIỂM CHỨNG]`**.

## 1. Thiết lập thực nghiệm

- Chạy trên **đúng cùng 10 fold** (`k = 10`, `seed = 42`, `max_depth = 8` thống nhất cho CV, benchmark và `cProfile`), cùng bước điền giá trị thiếu (`fit_imputer` trên từng fold huấn luyện).
- **ExplainTree:** chạy cả `criterion = "id3"` và `criterion = "c45"`. *(Lưu ý: C4.5 ở đây là phiên bản đơn giản hóa — dùng `GR = IG / SplitInfo` thuần túy, không lọc `IG ≥ trung bình` của Quinlan, và xử lý giá trị thiếu bằng điền trên tập huấn luyện thay vì trọng số phân số).*
- **scikit-learn:** `DecisionTreeClassifier(criterion="entropy", max_depth=8, random_state=42)`. Các cột rời rạc được mã hóa bằng **`OneHotEncoder(handle_unknown="ignore", sparse_output=False)`** học bên trong từng fold huấn luyện.
- Quy mô mẫu: `credit_approval` (690 dòng), `mushroom` (8.124 dòng), `adult` (mẫu 2.000 dòng, `seed = 42`; có cờ `--full-adult` để chạy toàn bộ 32.561 dòng). Chỉ số F1 là **F1-macro**.

## 2. Bảng kết quả (`experiments/results/summary.csv`)

| Bộ dữ liệu | Cỡ mẫu | Tiêu chí | ExplainTree Acc (±std) | ExplainTree F1 (±std) | sklearn Acc (±std) | sklearn F1 (±std) |
|---|---:|---|---:|---:|---:|---:|
| `credit_approval` | 690 | `id3` | `0.7986 (±0.0351)` | `0.7906 (±0.0398)` | `0.8261 (±0.0588)` | `0.8221 (±0.0599)` |
| `credit_approval` | 690 | `c45` | `0.8348 (±0.0411)` | `0.8280 (±0.0440)` | `0.8261 (±0.0588)` | `0.8221 (±0.0599)` |
| `mushroom` | 8.124 | `id3` | `1.0000 (±0.0000)` | `1.0000 (±0.0000)` | `1.0000 (±0.0000)` | `1.0000 (±0.0000)` |
| `mushroom` | 8.124 | `c45` | `1.0000 (±0.0000)` | `1.0000 (±0.0000)` | `1.0000 (±0.0000)` | `1.0000 (±0.0000)` |
| `adult` | 2.000 | `id3` | `0.7915 (±0.0233)` | `0.7100 (±0.0221)` | `0.8205 (±0.0267)` | `0.7348 (±0.0313)` |
| `adult` | 2.000 | `c45` | `0.8115 (±0.0383)` | `0.7168 (±0.0628)` | `0.8205 (±0.0267)` | `0.7348 (±0.0313)` |

## 3. Giải thích các khác biệt quan sát được

1. **`mushroom` (khớp hoàn toàn `1.0000` ở cả ID3, C4.5 và scikit-learn):**
   - 22 thuộc tính rời rạc phân tách rõ hai lớp ăn được/độc trong độ sâu `≤ 8`.
2. **`credit_approval` (`c45` đạt `0.8348` cao hơn cả `sklearn` `0.8261` và `id3` `0.7986`):**
   - Khác biệt thiết kế (đã biết từ mã nguồn): ID3 chia theo `IG` nên dễ ưu tiên thuộc tính rời rạc có nhiều giá trị, làm phân mảnh mẫu và tăng tỷ lệ gặp giá trị chưa thấy ở fold kiểm tra. C4.5 chọn ngưỡng liên tục theo `IG` (T2) rồi dùng `GR` để phạt thuộc tính rời rạc nhiều nhánh nên tổng quát tốt hơn trên tập 690 dòng này; trong khi `sklearn` chia nhị phân CART trên các cột One-Hot.
3. **`adult` (`sklearn` `0.8205` Acc / `0.7348` F1; `c45` `0.8115` Acc / `0.7168` F1; `id3` `0.7915` Acc / `0.7100` F1):**
   - Sau khi sửa `c45` chọn ngưỡng liên tục theo `IG` (khớp T2) thay vì `GR` thuần, F1-macro của `c45` trên `adult` tăng rõ rệt từ `0.6334` lên `0.7168` (tránh chọn các ngưỡng quá lệch ở hai đầu mút có `SplitInfo` nhỏ). Khoảng cách còn lại so với `sklearn` đến từ việc `sklearn` chia nhị phân One-Hot trên các cột rời rạc nhiều giá trị thay vì chia nhiều nhánh như ID3/C4.5 `[NHẬN ĐỊNH CẦN KIỂM CHỨNG]`.
