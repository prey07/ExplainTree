# 01 — Bảng độ phức tạp thời gian và bộ nhớ (M3)

Ký hiệu: `n = |D|` (số mẫu), `m = |F|` (số thuộc tính), `|C|` (số lớp), `|V|` (số giá trị phân biệt lớn nhất của một thuộc tính rời rạc), `d` (độ sâu cây), `L` (số lá), `N` (tổng số nút).

> **Nhãn kết luận (M5):** Các đánh giá tiệm cận trong trường hợp xấu nhất dưới đây là **`[ĐÃ CHỨNG MINH]`** dựa trên phân tích mã nguồn.

| Thuật toán / Hàm | File cài đặt | Thời gian (xấu nhất) | Bộ nhớ |
|---|---|---|---|
| Đọc và kiểm tra CSV | `data/loader.py` | `O(n · m)` | `O(n · m)` |
| Điền giá trị thiếu (`fit` / `apply`) | `data/imputer.py` | `O(n · m)` | `O(n · m)` |
| Chọn ngưỡng tối ưu 1 cột liên tục (T2) | `data/threshold.py` | `O(n log n)` | `O(n)` |
| Entropy `H(D)` | `tree/metrics.py` | `O(n)` | `O(|C|)` |
| Độ lợi thông tin `IG(D, A)` / `GR(D, A)` | `tree/metrics.py` | `O(n)` | `O(|V| · |C|)` |
| Dựng cây ID3 / C4.5 (1 nút) | `tree/builder.py` | `O(m · n log n)` | `O(n)` |
| Dựng toàn bộ cây (giới hạn độ sâu `d`) | `tree/builder.py` | `O(d · m · n log n)` | `O(N + (m + d) · n)` |
| Dự đoán 1 hồ sơ (`predict_one`) | `tree/builder.py` | `O(d)` | `O(1)` |
| Cắt tỉa giảm lỗi REP (`reduced_error_prune`) | `prune/rep.py` | `O(N + |D_val| · d²)` | `O(N + |D_val| · d)` |
| Trích toàn bộ quy tắc (`extract_rules`) | `explain/rules.py` | `O(N · (d + |V| log |V|))` | `O(N · (d + |V|))` |
| Giải thích 1 dự đoán (`explain_prediction`) | `explain/rules.py` | `O(d)` | `O(d)` |
| Phản thực tế tối tiểu (`find_counterfactual`, T4) | `explain/counterfactual.py` | `O(N · (d + |V|) · |V|)` | `O(N · (d + |V|))` |
| Kiểm chứng chéo `k`-fold | `eval/metrics.py` | `O(k · d · m · n log n)` | `O(n · m)` |
| Kiểm toán công bằng (`group_fairness_audit`) | `eval/fairness.py` | `O(n)` | `O(|G|)` |
