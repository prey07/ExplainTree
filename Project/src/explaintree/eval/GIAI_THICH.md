# GIAI_THICH — Module `src/explaintree/eval/` (N1, MR)

## (a) Module này làm gì? (kèm ví dụ đời thường)
- **`metrics.py`:** Chấm điểm mô hình bằng **kiểm chứng chéo `k` lần** (ví dụ `k = 10`: chia dữ liệu thành 10 phần, lần lượt lấy 1 phần làm đề thi và 9 phần còn lại học, rồi lấy trung bình). Đo `accuracy`, `F1-macro` và `F1-weighted`.
- **`fairness.py` (hướng mở rộng):** Kiểm tra xem tỷ lệ dự đoán dương tính (ví dụ dự đoán `>50K`) có bị chênh lệch quá lớn giữa các nhóm nhạy cảm (`sex`, `race`) hay không.

## (b) Ví dụ số nhỏ chạy tay từng bước
Giả sử dự đoán thu nhập `>50K` cho 4 người:
- Nhóm `Female`: 2 người, 0 người được dự đoán `>50K` → tỷ lệ `0.0`.
- Nhóm `Male`: 2 người, 1 người được dự đoán `>50K` → tỷ lệ `0.5`.
- Chênh lệch công bằng nhân khẩu học (`demographic_parity_diff`) = `|0.5 - 0.0| = 0.5`.

## (c) 5 câu hỏi giảng viên có thể hỏi & gợi ý trả lời
1. **Khác nhau giữa F1-macro và F1-weighted?** — F1-macro lấy trung bình cộng đều giữa các lớp (nhạy với lớp ít mẫu), còn F1-weighted nhân theo số lượng mẫu thật của từng lớp.
2. **Vì sao phải điền giá trị thiếu bên trong từng fold?** — Để tránh rò rỉ dữ liệu từ tập kiểm tra (fold hiện tại) sang tập huấn luyện (9 fold còn lại).
3. **Thuộc tính nhạy cảm (`sex`, `race`) có được dùng để dựng cây không?** — Không, chúng chỉ dùng để **kiểm toán sau khi dự đoán**.
4. **Chỉ số `demographic_parity_diff = 0` có nghĩa là gì?** — Tỷ lệ dự đoán dương tính bằng nhau giữa tất cả các nhóm được kiểm toán.
5. **Làm sao để kết quả chia fold lặp lại giống hệt nhau?** — Dùng `random.Random(seed)` với `seed` cố định (mặc định `42`).
