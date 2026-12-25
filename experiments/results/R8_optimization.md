# R8 — Một vòng tối ưu tốc độ dựng cây

Số liệu nằm trong `optimization.csv`, `optimization_profile.txt` và `machine.txt`, đều do
`python experiments/bench_optimization.py` sinh ra (`make experiments` cũng gọi script này).

## Cách đo

- Bản "trước" là commit `91992e1` lấy từ git, bản "sau" là mã hiện tại. Cả hai dựng cây sâu tối đa 8 tầng.
- Chỉ đo `build_tree`, không tính thời gian đọc tệp và điền ô trống.
- Đo 9 lần mỗi bản, chia 3 vòng xen kẽ, báo trung vị và khoảng tứ phân vị (Q1, Q3).
- Script dừng với lỗi nếu hai bản dựng ra hai cây khác nhau.

## Điểm nóng

Profiler cho thấy phần lớn thời gian nằm ở việc chấm điểm cột: `_group_by_distinct_value`,
`_score_numeric`, `_score_categorical`, `_partition_labels`. Mã cũ thêm từng phần tử vào danh sách
hàng triệu lần, và đổi kiểu lại cùng một ô dữ liệu ở mọi nút.

## Đã sửa gì

1. **Đếm trước, sắp xếp sau** (`data/threshold.py`): đếm cặp (giá trị, nhãn) rồi chỉ sắp xếp các cặp
   khác nhau. Ví dụ cột tuổi có hàng chục nghìn dòng nhưng chưa tới một trăm giá trị.
2. **Chỉ giữ số đếm** (`tree/metrics.py`): entropy cần số đếm, không cần chép lại danh sách nhãn.
3. **Đọc bảng theo cột một lần** (`tree/builder.py`): mỗi nút chỉ giữ chỉ số dòng, không tạo bảng con.

## Nhận xét

- `[KẾT QUẢ TÍNH TOÁN]` Trên các bộ dữ liệu đã đo, cây giữ nguyên và thời gian giảm (cột `speedup`).
- Mushroom được lợi ít nhất. Bộ này toàn cột rời rạc nên không dùng tới cải tiến số 1.
- Độ phức tạp xấu nhất không đổi, vẫn `O(d · m · n log n)`. Vòng này giảm hằng số, không đổi bậc.
