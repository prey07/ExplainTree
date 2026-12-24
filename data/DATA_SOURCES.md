# DATA_SOURCES — Nguồn dữ liệu công khai (N1, R5)

Tất cả 3 bộ dữ liệu được lấy từ **UCI Machine Learning Repository**, đều phát hành theo giấy phép **Creative Commons Attribution 4.0 International (CC BY 4.0)** (đã kiểm tra từ trang nguồn).

---

## 1. Adult (Census Income)

- **URL:** https://archive.ics.uci.edu/dataset/2/adult
- **Giấy phép:** CC BY 4.0 (ghi nhận nguồn UCI / Barry Becker & Ronny Kohavi, 1996)
- **Ngày truy cập:** 2026-12-20
- **Quy mô:** Tệp đầy đủ trên UCI có 48.842 dòng; **tệp `data/adult.csv` đã tải về chỉ chứa phần `adult.data` gồm 32.561 dòng**, 14 thuộc tính đầu vào + 1 cột nhãn. Thực nghiệm trong `experiments/run_all.py` lấy ngẫu nhiên **mẫu 2.000 dòng (`seed = 42`)** để chạy nhanh 10-fold CV trên máy cá nhân.
- **Cột nhãn:** `income` (`>50K` hoặc `<=50K`)
- **Kiểu dữ liệu & ô trống:** Hỗn hợp (6 cột số nguyên liên tục, 8 cột rời rạc); có giá trị thiếu ở `workclass`, `occupation`, `native-country`.
- **Cách xử lý dự kiến:**
  - Điền giá trị thiếu bằng giá trị phổ biến nhất (rời rạc) / trung vị (liên tục) tính **trên tập huấn luyện**.
  - Thuộc tính nhạy cảm `sex` và `race`: **không đưa vào cây để dự đoán**, chỉ giữ lại để **kiểm toán công bằng theo nhóm** (hướng mở rộng).
  - **Lưu ý về kết quả kiểm toán công bằng (`experiments/results/fairness_adult.csv`):** được tính trực tiếp **trên chính tập huấn luyện** (mẫu 2.000 dòng, `seed = 42`), không phải tập kiểm tra độc lập; đồng thời có **nhóm rất nhỏ** trong thuộc tính `race` (ví dụ `Other`: 12 mẫu, `Amer-Indian-Eskimo`: 20 mẫu, `Asian-Pac-Islander`: 63 mẫu), nên chênh lệch tỷ lệ dương tính (`dp_diff`) chịu phương sai lớn và không nên suy rộng.

## 2. Mushroom

- **URL:** https://archive.ics.uci.edu/dataset/73/mushroom
- **Giấy phép:** CC BY 4.0 (ghi nhận nguồn UCI / Jeff Schlimmer, 1987)
- **Ngày truy cập:** 2026-12-20
- **Quy mô:** 8.124 dòng, 22 thuộc tính đầu vào + 1 cột nhãn
- **Cột nhãn:** `poisonous` / lớp ăn được hay độc (`e` / `p`)
- **Kiểu dữ liệu & ô trống:** 22 thuộc tính đều rời rạc; có giá trị thiếu ở thuộc tính `stalk-root`.
- **Cách xử lý dự kiến:** Điền giá trị thiếu bằng giá trị phổ biến nhất tính trên tập huấn luyện.

## 3. Credit Approval

- **URL:** https://archive.ics.uci.edu/dataset/27/credit+approval
- **Giấy phép:** CC BY 4.0 (ghi nhận nguồn UCI / Ross Quinlan) — *Lưu ý: đây là bộ Credit Approval gốc, không phải bản Statlog (Australian Credit Approval).*
- **Ngày truy cập:** 2026-12-20
- **Quy mô:** 690 dòng, 15 thuộc tính đầu vào + 1 cột nhãn
- **Cột nhãn:** `A16` (`+` hoặc `-`)
- **Kiểu dữ liệu & ô trống:** Hỗn hợp (cột số liên tục và cột rời rạc); tên cột và giá trị rời rạc đã được ẩn danh thành ký hiệu (`A1`–`A15`) để bảo mật; có giá trị thiếu ở một số thuộc tính.
- **Cách xử lý dự kiến:** Điền giá trị thiếu bằng giá trị phổ biến nhất (rời rạc) / trung vị (liên tục) tính trên tập huấn luyện.
