# GIAI_THICH — Module `src/explaintree/prune/` (F3)

## (a) Module này làm gì? (kèm ví dụ đời thường)
`prune/` giống như **cắt tỉa cành thừa của cây**: nếu một cây quyết định mọc quá sâu, nó dễ học thuộc cả dữ liệu nhiễu. Cắt tỉa giảm lỗi (REP) duyệt từ dưới lên trên; tại mỗi nút trong, nó thử thay cả cây con bằng **một lá mang nhãn đa số**, rồi so độ chính xác trên các mẫu của **tập kiểm định riêng** đi tới nút đó. Nếu độ chính xác **không giảm** (`≥`), ta giữ lá đó và bỏ cây con.

## (b) Ví dụ số nhỏ chạy tay từng bước
Giả sử nút con `N` có `class_counts = {yes: 3, no: 1}` (`majority_label = yes`).
- Trên tập kiểm định (4 mẫu rơi vào `N`):
  - Trước khi cắt tỉa, cây con dưới `N` đoán đúng 2/4 mẫu (`acc = 0.50`).
  - Thử thay `N` bằng lá `yes`: đoán đúng 3/4 mẫu (`acc = 0.75`).
- Vì `0.75 ≥ 0.50`, ta thay `N` bằng lá `yes`. Số nút giảm đi, độ chính xác trên tập kiểm định tăng.

## (c) 5 câu hỏi giảng viên có thể hỏi & gợi ý trả lời
1. **Vì sao phải dùng tập kiểm định riêng, không dùng tập huấn luyện để cắt tỉa?** — Trên tập huấn luyện, cây càng sâu luôn càng khớp; cắt tỉa sẽ xóa mất các nhánh có ích hoặc ngược lại không cắt được gì.
2. **Vì sao duyệt từ dưới lên (hậu thứ tự)?** — Để dọn sạch các nhánh nhiễu ở tầng lá trước, rồi so nút cha với cây con **đã cắt**. Cắt ở một nút chỉ ảnh hưởng các mẫu đi tới nút đó, nên mỗi nút chỉ cần xét mẫu của mình.
3. **Bất biến quan trọng nhất của REP là gì?** — Số nút sau khi cắt tỉa luôn **nhỏ hơn hoặc bằng** số nút ban đầu (`nodes_after ≤ nodes_before`).
4. **Dùng dấu `≥` thay vì `>` có lợi gì?** — Nếu lá đơn giản đạt cùng độ chính xác với cây con phức tạp, ưu tiên cây gọn hơn (nguyên lý Dao cạo Occam) để dễ giải thích.
5. **Có làm thay đổi cây gốc không?** — Không, hàm dựng các nút mới bằng `dataclasses.replace` nên cây gốc còn nguyên, người dùng vẫn so sánh được trước và sau.
