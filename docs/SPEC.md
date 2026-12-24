# SPEC — Yêu cầu của đề (trích từ file "DANH SÁCH BÀI TẬP LỚN")

Nguồn: Bộ đề bài tập lớn học phần Toán rời rạc, Trường Đại học Việt Nhật – ĐHQGHN.
File này là bản **trích gọn** để làm việc. Khi có tranh cãi, đề gốc có giá trị cao hơn.
Mọi mục F, T, N đều **bắt buộc**; phần "Hướng mở rộng" chỉ cộng điểm, trừ trường hợp ghi ở mục 6.

---

## 1. Đề tài 32: ExplainTree

- **Tên:** ExplainTree – hệ hỗ trợ quyết định bằng cây quyết định có giải thích
- **Mức độ:** ★★☆☆ (khá). Nhóm 3–4 sinh viên.
- **Dạng sản phẩm:** ứng dụng web học máy có giải thích
- **Công nghệ gợi ý:** Python (lõi tự cài đặt); FastAPI; React; scikit-learn chỉ để đối chứng
- **Nội dung giáo trình:** 5.2.2 Cây quyết định; 5.2.3 Entropy; 5.3 Duyệt cây; 1.2.4 Dạng chuẩn tắc tuyển
- **Bối cảnh:** các lĩnh vực cần giải trình (xét duyệt hồ sơ, tư vấn học tập, đánh giá rủi ro tín dụng) đòi hỏi
  mô hình nêu lý do cho từng quyết định. Đề tài phát triển Dự án 5.3 của giáo trình thành ứng dụng web xây dựng,
  đánh giá, cắt tỉa và giải thích cây quyết định trên dữ liệu bảng. Sản phẩm là công cụ hỗ trợ, không thay thế
  quyết định của chuyên gia.

## 2. Mô hình toán học (gợi ý của đề; nhóm được điều chỉnh nếu lập luận được)

- Tập mẫu D có nhãn lớp; entropy H(D) = − Σ_c p_c log2 p_c.
- Độ lợi thông tin của thuộc tính A: IG(D, A) = H(D) − Σ_v (|D_v| / |D|) H(D_v); tỷ số độ lợi GR = IG / SplitInfo.
- Cây quyết định biểu diễn hàm phân lớp f. Tập đầu vào được phân vào lớp c là **hợp rời của các ô** ứng với
  các lá mang nhãn c, tức là một biểu thức dạng **tuyển chuẩn tắc** trên các điều kiện ngưỡng.

## 3. Yêu cầu chức năng (F)

| Mã | Yêu cầu |
|---|---|
| **F1** | Tải dữ liệu CSV; chọn cột mục tiêu; xử lý thuộc tính rời rạc, liên tục (chọn ngưỡng) và giá trị thiếu. |
| **F2** | Xây cây theo ID3 và C4.5; điều chỉnh độ sâu tối đa, số mẫu tối thiểu ở lá; vẽ cây tương tác. |
| **F3** | Cắt tỉa (giảm lỗi hoặc theo chi phí–độ phức tạp); so sánh độ chính xác trước và sau trên tập kiểm tra. |
| **F4** | Giải thích từng dự đoán: đường đi quyết định, quy tắc dạng "NẾU … THÌ …"; xuất toàn bộ cây thành tập quy tắc. |
| **F5** | Phân tích phản thực tế: thay đổi ít nhất thuộc tính nào để đổi kết quả dự đoán. |

## 4. Yêu cầu về thuật toán và chứng minh (T)

| Mã | Yêu cầu |
|---|---|
| **T1** | Chứng minh IG(D, A) ≥ 0 (dùng tính lõm của entropy hoặc bất đẳng thức Jensen) và đẳng thức xảy ra khi A độc lập với nhãn trên D. |
| **T2** | Chứng minh thuật toán chọn ngưỡng tối ưu cho thuộc tính liên tục chỉ cần xét các điểm giữa hai giá trị liên tiếp có nhãn khác nhau; phân tích độ phức tạp O(n log n) cho mỗi thuộc tính. |
| **T3** | Chứng minh mọi hàm Boole n biến biểu diễn được bằng một cây quyết định, và tồn tại hàm cần cây có 2ⁿ lá (ví dụ hàm chẵn lẻ). |
| **T4** | Cài đặt tìm phản thực tế bằng duyệt cây và chứng minh kết quả là tối tiểu theo số thuộc tính thay đổi. |

## 5. Dữ liệu và tiêu chí nghiệm thu (N)

| Mã | Yêu cầu |
|---|---|
| **N1** | Ít nhất **ba** bộ dữ liệu công khai có giấy phép (ví dụ từ kho UCI); báo cáo độ chính xác, F1 bằng kiểm chứng chéo 10 lần. |
| **N2** | So sánh với DecisionTreeClassifier của scikit-learn và giải thích các khác biệt quan sát được. |
| **N3** | Báo cáo có mục thảo luận về thiên lệch dữ liệu và giới hạn khi áp dụng vào quyết định liên quan đến con người. |

## 6. Hướng mở rộng

- Rừng ngẫu nhiên và độ quan trọng thuộc tính; đánh đổi giữa độ chính xác và khả năng giải thích.
- Kiểm tra tính công bằng theo nhóm (tỷ lệ dương tính giữa các nhóm).

**Lưu ý (mục 1.9 của đề):** nhóm chọn đề mức khá phải hoàn thành **ít nhất một hướng mở rộng** để có thể đạt
điểm tối đa ở tiêu chí sản phẩm. Phần mở rộng còn được cộng tối đa 1,0 điểm (tổng không quá 10).

---

## 7. Yêu cầu chung về toán học (M) — áp dụng cho mọi đề

| Mã | Yêu cầu |
|---|---|
| **M1** | Phát biểu hình thức: dữ liệu vào, dữ liệu ra, biến, ràng buộc, mục tiêu bằng ký hiệu toán; mỗi đối tượng thực tiễn ánh xạ rõ tới một đối tượng toán học. |
| **M2** | Chứng minh tính đúng của thuật toán lõi bằng bất biến vòng lặp, quy nạp hoặc lập luận trao đổi. Định lý kinh điển trích dẫn có nguồn và đủ giả thiết. |
| **M3** | Phân tích độ phức tạp thời gian và bộ nhớ trong trường hợp xấu nhất. |
| **M4** | Với bài toán tối ưu: phân biệt nghiệm tối ưu đã chứng nhận và nghiệm khả thi tốt nhất; khi xấp xỉ/nhánh cận cần báo cận dưới, cận trên, gap, thời gian chạy, điều kiện dừng. |
| **M5** | Phân biệt ba loại kết quả: (a) mệnh đề đã chứng minh, (b) kết quả tính toán trên dữ liệu thử nghiệm, (c) nhận định cần kiểm chứng thêm. Không suy rộng từ dữ liệu minh họa. |
| **M6** | **Hình thức hóa bằng Lean 4** ít nhất một định lý then chốt (phát biểu và chứng minh, **không còn `sorry`**). Mỗi đề gợi ý một định lý ứng viên trong phần T; nhóm được chọn định lý khác có độ khó tương đương nếu giảng viên đồng ý. Tệp Lean được kiểm tra tự động trong CI (R9). Khuyến khích chứng minh tính đúng của chính hàm cài đặt. |
| **M7** | Cận dưới và độ khó: nêu cận dưới đã biết cho bài toán trung tâm và chứng minh ít nhất một kết quả loại này, hoặc giải thích vì sao thuật toán tối ưu tiệm cận. |

## 8. Yêu cầu chung về sản phẩm phần mềm (R)

| Mã | Yêu cầu |
|---|---|
| **R1** | **Lõi thuật toán tự cài đặt.** Thư viện có sẵn (NetworkX, SymPy, PySAT, OR-Tools, scikit-learn, …) chỉ dùng làm lời giải đối chứng, hoặc cho thành phần không thuộc lõi (giao diện, vẽ biểu đồ, đọc tệp, bản đồ nền). |
| **R2** | **Kiến trúc tách lớp:** (i) thư viện lõi (khuyến nghị Python); (ii) lớp dịch vụ REST (FastAPI hoặc Flask); (iii) lớp giao diện (web: React, Vue hoặc Streamlit; …). |
| **R3** | **Kiểm thử:** đơn vị cho lõi (độ phủ nhánh ≥ 85%); đối chứng với vét cạn hoặc lời giải tham chiếu trên dữ liệu nhỏ; **kiểm thử thuộc tính** (ví dụ Hypothesis) bắt buộc cho mọi bất biến đã chứng minh ở M2; **kiểm thử đột biến** trên ít nhất một mô-đun lõi, báo cáo tỷ lệ đột biến bị phát hiện. |
| **R4** | **Tái lập:** README hướng dẫn cài đặt; tệp khai báo phụ thuộc có phiên bản; tập lệnh chạy lại toàn bộ thực nghiệm; khuyến khích Docker; mọi bộ sinh ngẫu nhiên có seed cố định. |
| **R5** | **Dữ liệu:** ghi rõ nguồn, giấy phép, ngày truy cập. Không thu thập hoặc công bố dữ liệu cá nhân khi chưa có đồng ý; dữ liệu nhạy cảm phải ẩn danh hoặc thay bằng dữ liệu tổng hợp. |
| **R6** | **Khả dụng:** có giao diện cho người dùng cuối; xử lý dữ liệu vào sai định dạng mà không dừng đột ngột; hiển thị kết quả kèm giải thích (bước tính, chứng nhận, trực quan hóa). |
| **R7** | **Triển khai:** truy cập được để demo (máy chủ của nhóm, đám mây miễn phí hoặc tệp cài đặt), hoặc chạy được bằng một lệnh từ mã nguồn. |
| **R8** | **Hiệu năng:** đo có hệ thống (lặp đủ số lần, báo trung vị và khoảng tứ phân vị, ghi cấu hình máy); dùng profiler tìm điểm nóng; trình bày ít nhất một vòng tối ưu có số liệu trước/sau. Đạt các ngưỡng nêu ở mục Dữ liệu và tiêu chí nghiệm thu. |
| **R9** | **Quy trình kỹ thuật:** CI (ví dụ GitHub Actions) tự chạy kiểm thử, đo độ phủ, kiểm tra kiểu tĩnh (mypy) và kiểm tra tệp Lean. Mọi thay đổi vào nhánh chính qua pull request có ít nhất một thành viên khác duyệt. |

## 9. Hồ sơ nộp khi hoàn thành (mục 1.6)

1. Báo cáo PDF 25–40 trang, theo cấu trúc Phụ lục A (LaTeX hoặc Word theo mẫu của khoa).
2. Mã nguồn: đường dẫn kho Git và bản nén tại thời điểm nộp; gắn thẻ phiên bản `v1.0`.
3. Sản phẩm chạy được: địa chỉ truy cập hoặc tệp cài đặt, kèm tài khoản demo nếu có.
4. Video demo không quá 5 phút: luồng sử dụng chính và một ca kiểm chứng tính đúng.
5. Slide bảo vệ và bảng phân công có chữ ký xác nhận của các thành viên.

Bảo vệ: trình bày 15 phút, demo trực tiếp, vấn đáp 10 phút.

## 10. Thang đánh giá (mục 1.7)

| Tiêu chí | Trọng số |
|---|---|
| Mô hình toán và chứng minh | 25% |
| Thuật toán và độ phức tạp | 20% |
| Sản phẩm phần mềm | 25% |
| Kiểm thử và thực nghiệm | 15% |
| Báo cáo và bảo vệ | 15% |

- Điểm cá nhân = điểm nhóm × hệ số đóng góp α ∈ [0,5; 1,1], xác định qua vấn đáp, bảng phân công và lịch sử commit.
  Mỗi thành viên phải giải thích được mô hình toán và mã lõi do mình phụ trách.
- **Thiếu hình thức hóa Lean 4 (M6)** → điểm "Mô hình toán và chứng minh" **không quá 6,0**.
- **Không đạt ngưỡng quy mô ở mục Dữ liệu và tiêu chí nghiệm thu** (ở đề này là N1: ≥ 3 bộ dữ liệu, kiểm chứng
  chéo 10 lần) → điểm "Kiểm thử và thực nghiệm" **không quá 6,0**.

## 11. Liêm chính học thuật và AI (mục 1.8)

- Sao chép mã hoặc báo cáo của nhóm khác hay nguồn công khai mà không trích dẫn bị xử lý theo quy chế; điểm có thể bị hủy.
- **Được dùng AI tạo sinh** hỗ trợ lập trình và soạn thảo, với điều kiện **khai báo trong phụ lục báo cáo**:
  công cụ, mục đích, phần nội dung chịu ảnh hưởng. Nhóm chịu trách nhiệm hoàn toàn về tính đúng của chứng minh, mã và số liệu.
- Mọi số liệu thực nghiệm phải được tạo ra từ mã nguồn đã nộp; số liệu không tái lập được coi là không hợp lệ.

## 12. Lộ trình 4 giai đoạn (Bảng 1 của đề, không gắn mốc thời gian)

| Giai đoạn | Sản phẩm đầu ra |
|---|---|
| GĐ1. Đề cương | Đề cương 2–3 trang: phát biểu bài toán, mô hình toán sơ bộ, kiến trúc phần mềm, kế hoạch dữ liệu, bảng phân công. |
| GĐ2. Lõi thuật toán | Mô hình toán hoàn chỉnh; lõi chạy được trên dữ liệu nhỏ; bộ kiểm thử đối chứng với vét cạn. |
| GĐ3. Sản phẩm thử nghiệm | Bản beta có giao diện; kết quả thực nghiệm sơ bộ; bản nháp báo cáo. |
| GĐ4. Hoàn thiện và bảo vệ | Hồ sơ hoàn chỉnh (mục 9). |

Mỗi nhóm có một kho Git, ghi rõ lịch sử đóng góp từng thành viên.
