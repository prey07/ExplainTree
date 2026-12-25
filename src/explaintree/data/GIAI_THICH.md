# GIAI_THICH — Module `src/explaintree/data/` (F1, T2)

## (a) Module này làm gì? (kèm ví dụ đời thường)

Module `data/` là khâu **"sơ chế nguyên liệu"** trước khi đưa vào dựng cây quyết định:
1. **`loader.py`:** Đọc tệp CSV, kiểm tra lỗi nhập liệu (file rỗng, thiếu cột, sai số) và tự phân loại cột nào là số (`numeric`, ví dụ *tuổi*), cột nào là chữ/nhãn (`categorical`, ví dụ *nghề nghiệp*).
2. **`imputer.py`:** Xử lý ô bị trống. Ví dụ khi khảo sát hồ sơ, có người quên điền *tuổi* hoặc *thành phố*:
   - Cột chữ điền giá trị **phổ biến nhất** (mode).
   - Cột số điền **trung vị** (median — giá trị đứng giữa, ít bị lệch bởi số quá lớn/nhỏ).
   - *Nguyên tắc vàng:* Chỉ tính mode/median trên **tập huấn luyện**, tuyệt đối không nhìn vào tập kiểm tra (tránh "lộ đề" / rò rỉ dữ liệu).
3. **`threshold.py`:** Với cột số liên tục (như *thu nhập*), tìm **điểm cắt (ngưỡng)** tốt nhất để chia làm 2 nhóm (`≤ ngưỡng` và `> ngưỡng`), chỉ xét tại các **điểm biên đổi nhãn** (định lý T2).

---

## (b) Ví dụ số nhỏ chạy tay từng bước

Giả sử ta có 4 hồ sơ trong **tập huấn luyện** với cột số `Diem` và cột nhãn `KetQua` (`Dau` / `Rot`):

| Hồ sơ | `Diem` | `KetQua` |
|---|---|---|
| 1 | `4.0` | `Rot` |
| 2 | `?` (thiếu) | `Rot` |
| 3 | `6.0` | `Dau` |
| 4 | `8.0` | `Dau` |

1. **Điền giá trị thiếu (`imputer.py`):**
   - Các giá trị không thiếu của `Diem` trong tập huấn luyện là `[4.0, 6.0, 8.0]`.
   - Trung vị = `6.0`. Hồ sơ 2 được điền `Diem = 6.0`.
   - Ghi nhận: `"trung vị (median = 6); đã điền 1 ô"`.
2. **Tìm ngưỡng tối ưu (`threshold.py`):**
   - Đếm từng cặp (giá trị, nhãn) rồi sắp xếp theo `Diem`: `(4.0, Rot): 1`, `(6.0, Rot): 1`, `(6.0, Dau): 1`, `(8.0, Dau): 1`. Nếu có 100 hồ sơ `(6.0, Dau)` thì vẫn chỉ là một cặp với số đếm 100, nên sắp xếp nhanh hơn.
   - Gom theo giá trị phân biệt: `4.0` (`{Rot: 1}`), `6.0` (`{Rot: 1, Dau: 1}`), `8.0` (`{Dau: 1}`).
   - Điểm giữa:
     - `t_1 = (4.0 + 6.0) / 2 = 5.0` (đổi nhãn vì `6.0` có `Dau`) → tính `IG(5.0) = 1.0 - (3/4)·H(1/3, 2/3) ≈ 0.3113`.
     - `t_2 = (6.0 + 8.0) / 2 = 7.0` (đổi nhãn vì `6.0` có `Rot`) → tính `IG(7.0) ≈ 0.3113`.
   - Chọn ngưỡng đầu tiên đạt điểm cao nhất: `t* = 5.0`.

---

## (c) 5 câu hỏi giảng viên có thể hỏi & gợi ý trả lời

1. **Vì sao không tính trung vị/mode trên toàn bộ dữ liệu rồi mới chia tập huấn luyện – kiểm tra?**
   - *Trả lời:* Nếu dùng thông tin của tập kiểm tra để tính trung vị, mô hình đã gián tiếp "nhìn thấy" phân phối của tập kiểm tra (rò rỉ dữ liệu), làm độ chính xác đánh giá bị lạc quan giả tạo.
2. **Vì sao cột số dùng trung vị (median) mà không dùng trung bình (mean)?**
   - *Trả lời:* Trung vị ít bị kéo lệch bởi giá trị ngoại lai (ví dụ một người có thu nhập 10 tỷ trong nhóm thu nhập 10 triệu).
3. **Tại sao chọn ngưỡng chỉ cần xét điểm giữa hai giá trị có nhãn khác nhau (T2)?**
   - *Trả lời:* Giữa các giá trị cùng một nhãn, hàm entropy có trọng số là hàm lõm theo số phần tử chuyển sang trái, nên cực tiểu (tức `IG` cực đại) luôn nằm ở hai đầu mút nơi nhãn thay đổi. Nhờ vậy giảm số phép thử và chạy trong `O(n log n)`.
4. **Nếu nhiều mẫu có cùng giá trị số `x` nhưng nhãn khác nhau (như `6.0` ở ví dụ trên) thì xử lý thế nào?**
   - *Trả lời:* `threshold.py` gom tất cả mẫu cùng giá trị `6.0` vào một nhóm trước khi xét điểm cắt, vì mọi ngưỡng `≤ t` đều đưa toàn bộ nhóm `6.0` sang cùng một nhánh, không thể tách hai mẫu bằng nhau.
5. **Nếu một cột trong tập huấn luyện toàn bộ đều là ô trống thì sao?**
   - *Trả lời:* `fit_imputer` sẽ ném lỗi `DataFormatError` với thông báo tiếng Việt rõ ràng để người dùng biết và loại bỏ cột đó, thay vì âm thầm điền giá trị sai.
