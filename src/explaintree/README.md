# explaintree

Package lõi thuật toán cây quyết định có giải thích (Python thuần).
- `data/`: đọc CSV, xử lý giá trị thiếu, chọn ngưỡng (F1, T2).
- `tree/`: entropy, IG, GR, ID3, C4.5, cấu trúc `Node` (F2, T1).
- `prune/`: cắt tỉa giảm lỗi và chi phí–độ phức tạp (F3).
- `explain/`: quy tắc NẾU–THÌ và phản thực tế (F4, F5, T4).
- `eval/`: kiểm chứng chéo, accuracy, F1, kiểm tra công bằng (N1, MR).
