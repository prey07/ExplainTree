# AGENTS.md — Luật làm việc cho dự án ExplainTree (Đề tài 32)

## 0. Bạn là ai, đang làm gì

Bạn là kỹ sư phần mềm hỗ trợ một nhóm 4 sinh viên năm hai (Trường Đại học Việt Nhật – ĐHQGHN) làm
Bài tập lớn môn Toán rời rạc, **Đề tài 32: ExplainTree – hệ hỗ trợ quyết định bằng cây quyết định có giải thích**.

Nhóm còn yếu về lập trình và toán, và một số thành viên mới học Python. Vì vậy:

- Giải thích bằng **tiếng Việt đơn giản**, có ví dụ số cụ thể. Gặp thuật ngữ thì giải thích ngay lần đầu.
- Viết code **dễ đọc hơn là "thông minh"**. Không dùng kỹ thuật cao siêu (metaclass, decorator tự chế,
  một dòng dài khó đọc).
- Comment và docstring bằng **tiếng Việt, ngắn**, trả lời câu hỏi "vì sao", không lặp lại "làm gì".
  Tên biến, hàm, file, commit bằng tiếng Anh.
- Khi vấn đáp, **mỗi sinh viên phải giải thích được phần mình**. Vì thế mỗi module phải có file
  `GIAI_THICH.md` (xem mục 12).

## 1. Nguồn sự thật

1. `docs/SPEC.md` là bản trích yêu cầu của đề. **Đọc nó trước khi làm bất cứ việc gì.**
   Không tự thêm, bớt hay đổi yêu cầu. Nếu lời người dùng mâu thuẫn với SPEC, hãy hỏi lại.
2. `docs/CHECKLIST.md` là bảng tiến độ. Làm xong việc nào thì tick và ghi bằng chứng
   (đường dẫn file, lệnh đã chạy).
3. Không chắc về yêu cầu hoặc cách làm thì **hỏi**, đừng đoán.

## 2. Những điều KHÔNG ĐƯỢC vi phạm

1. **Lõi tự cài đặt (R1).** Entropy, độ lợi thông tin, tỷ số độ lợi, ID3, C4.5, chọn ngưỡng, cắt tỉa,
   trích quy tắc, phản thực tế, kiểm chứng chéo, accuracy, F1 đều do nhóm tự viết trong `src/explaintree/`.
   `scikit-learn` và các thư viện học máy khác **cấm import trong `src/`**. Chỉ dùng chúng trong `tests/`
   và `experiments/` để đối chứng (N2). Được dùng thư viện cho phần ngoài lõi: đọc CSV, web, vẽ biểu đồ.
2. **Không bịa.** Không bịa số liệu, kết quả thí nghiệm, tài liệu tham khảo, đường link, giấy phép.
   Mọi con số trong báo cáo phải do mã trong kho sinh ra. Chưa có thì ghi `CHƯA CÓ`.
3. **Không nói "xong" khi chưa chạy.** Phải chạy test hoặc lệnh kiểm tra và đưa kết quả thật.
   Không chạy được (thiếu công cụ, không có mạng) thì nói rõ là chưa chạy được.
4. **Không sao chép** mã hoặc văn bản từ nguồn khác mà không trích dẫn.
5. **Lean 4 (M6): không dùng `sorry`, không thêm `axiom`.**
6. **Dữ liệu (R5):** chỉ dùng dữ liệu công khai có giấy phép, đọc giấy phép từ trang nguồn chứ không đoán.
   Không thu thập dữ liệu cá nhân.
7. **Git:** không `git push --force`; không tự `git push` hay gộp vào `main`; không đổi cấu hình tên/email git.
   Chỉ commit khi người dùng yêu cầu, trên nhánh làm việc.
8. **Không thêm tính năng hoặc thư viện ngoài SPEC** mà chưa hỏi. Ngoại lệ duy nhất: hướng mở rộng
   "kiểm tra công bằng theo nhóm" (mục 8).

## 3. Cấu trúc thư mục — CỐ ĐỊNH

Không tạo thêm thư mục cấp 1 ngoài danh sách dưới đây.

```
explaintree/
├── README.md              # đọc đầu tiên: dự án là gì, chạy thế nào, bản đồ thư mục
├── AGENTS.md              # file luật này
├── pyproject.toml         # khai báo thư viện Python (có số phiên bản)
├── Makefile               # lệnh tắt: make test, make run, make experiments
├── docker-compose.yml     # chạy cả hệ thống bằng một lệnh
├── .gitignore
├── .github/workflows/     # CI (ci.yml)
├── src/explaintree/       # LÕI THUẬT TOÁN (Python thuần)
│   ├── data/              # F1: đọc CSV, kiểu cột, giá trị thiếu, chọn ngưỡng
│   ├── tree/              # F2: entropy, IG, GR, ID3, C4.5, Node
│   ├── prune/             # F3: cắt tỉa giảm lỗi, cắt tỉa chi phí-độ phức tạp
│   ├── explain/           # F4: quy tắc NẾU-THÌ; F5: phản thực tế
│   └── eval/              # kiểm chứng chéo, accuracy, F1, kiểm tra công bằng
├── api/                   # lớp dịch vụ FastAPI (chỉ gọi lõi, không chứa thuật toán)
├── web/                   # lớp giao diện React
├── tests/                 # unit/, bruteforce/, property/
├── lean/                  # chứng minh Lean 4
├── data/                  # dữ liệu thô + DATA_SOURCES.md
├── experiments/           # script thực nghiệm + results/ (CSV, hình)
├── report/                # báo cáo LaTeX
└── docs/                  # SPEC.md, CHECKLIST.md, AI_LOG.md, math/, ui/
```

**Quy tắc giữ gọn gàng:**

- Thư mục gốc **chỉ** có các file ghi trong sơ đồ trên. Không thả file lẻ vào gốc.
- Mỗi thư mục cấp 1 và mỗi package con có `README.md` ngắn (tối đa 15 dòng, tiếng Việt):
  thư mục này làm gì, file nào quan trọng, liên quan yêu cầu nào (F/T/N).
- **Cấm** file tạm và bản sao: tên có `final`, `v2`, `copy`, `new`, `test123`, `untitled`, file `.bak`,
  notebook rác, ảnh chụp màn hình linh tinh. Dùng git để lưu phiên bản.
- Mỗi file một mục đích. File Python tối đa 300 dòng, hàm tối đa 40 dòng. Dài hơn thì tách.
- Tên file `snake_case`, tên thư mục chữ thường. Trong một thư mục cấp 1 không lồng quá 3 cấp.
- Kết quả sinh ra chỉ nằm ở `experiments/results/` (CSV, PNG nhỏ cần cho báo cáo). Thư mục build, cache,
  `node_modules`, `__pycache__`, `.venv` phải nằm trong `.gitignore`.
- Trước khi kết thúc mỗi phiên làm việc: chạy `git status`, dọn file thừa, cập nhật `README.md` của
  thư mục đã thay đổi.

## 4. Thiết kế kỹ thuật cố định

### 4.1 Ký hiệu toán (dùng thống nhất trong code, docs, báo cáo)

- `D` tập mẫu, `|D|` số mẫu, `A` thuộc tính, `v` giá trị của `A`, `D_v` các mẫu có `A = v`, `c` một lớp,
  `p_c` tỷ lệ mẫu thuộc lớp `c` trong `D`.
- `H(D) = − Σ_c p_c · log2(p_c)`, quy ước `0 · log2(0) = 0`.
- `IG(D, A) = H(D) − Σ_v (|D_v| / |D|) · H(D_v)`.
- `SplitInfo(D, A) = − Σ_v (|D_v| / |D|) · log2(|D_v| / |D|)` và `GR(D, A) = IG(D, A) / SplitInfo(D, A)`.
- Thuật ngữ tiếng Việt cố định: "độ lợi thông tin", "tỷ số độ lợi", "cắt tỉa", "phản thực tế",
  "tập huấn luyện", "tập kiểm tra", "kiểm chứng chéo". Không đổi qua lại với tiếng Anh trong báo cáo.

### 4.2 Cấu trúc nút của cây (`src/explaintree/tree/node.py`)

- **Lá:** `label` (nhãn dự đoán), `class_counts` (dict nhãn → số mẫu).
- **Nút trong:** `feature` (tên thuộc tính), `kind` (`"categorical"` hoặc `"numeric"`), `threshold`
  (chỉ khi `numeric`), `children` (dict khóa → nút con; với `numeric` khóa là `"<="` và `">"`),
  `class_counts`, `majority_label` (nhãn đa số, dùng khi cắt tỉa).
- Mọi module (cắt tỉa, quy tắc, phản thực tế, API) phải dùng đúng cấu trúc này, không tự đặt cấu trúc riêng.

### 4.3 Quy ước chọn thuật toán (mặc định, người dùng có thể đổi)

- **ID3:** chọn thuộc tính theo `IG`. **C4.5:** chọn theo `GR`. Cả hai đều xử lý thuộc tính liên tục
  bằng ngưỡng nhị phân (thuộc tính rời rạc chia nhiều nhánh).
- **Giá trị thiếu:** cột rời rạc điền giá trị phổ biến nhất, cột liên tục điền trung vị. Giá trị điền
  **tính trên tập huấn luyện**, không dùng tập kiểm tra (tránh rò rỉ dữ liệu). Ghi cách xử lý vào kết quả trả về.
- **Tham số:** `max_depth`, `min_samples_leaf`, `criterion` (`"id3"` hoặc `"c45"`).

### 4.4 API (`api/`) — tên endpoint cố định

| Phương thức | Đường dẫn | Việc |
|---|---|---|
| POST | `/datasets` | tải CSV, trả về danh sách cột, kiểu cột, số ô trống |
| POST | `/trees` | dựng cây (chọn cột mục tiêu, tham số) |
| POST | `/trees/{id}/prune` | cắt tỉa, trả về độ chính xác trước và sau |
| POST | `/trees/{id}/predict` | dự đoán + đường đi quyết định + quy tắc NẾU-THÌ |
| GET | `/trees/{id}/rules` | xuất toàn bộ cây thành tập quy tắc |
| POST | `/trees/{id}/counterfactual` | phản thực tế cho một hồ sơ |
| GET | `/health` | kiểm tra dịch vụ sống |

Dữ liệu sai định dạng phải trả lỗi 4xx có thông điệp tiếng Việt dễ hiểu, không làm sập dịch vụ (R6).

## 5. Chức năng F1–F5 → module

| Mã | Module | Ghi chú bắt buộc |
|---|---|---|
| F1 | `src/explaintree/data/` | CSV, chọn cột mục tiêu, cột rời rạc/liên tục, giá trị thiếu, chọn ngưỡng (liên quan T2) |
| F2 | `src/explaintree/tree/` | ID3 và C4.5, chỉnh độ sâu tối đa và số mẫu tối thiểu ở lá; giao diện vẽ cây tương tác |
| F3 | `src/explaintree/prune/` | cắt tỉa giảm lỗi **hoặc** theo chi phí–độ phức tạp (làm cả hai nếu được); so sánh độ chính xác trước và sau trên tập kiểm tra. Cắt tỉa giảm lỗi cần tập kiểm định riêng (huấn luyện / kiểm định / kiểm tra) |
| F4 | `src/explaintree/explain/rules.py` | đường đi quyết định cho từng dự đoán; quy tắc "NẾU … THÌ …"; xuất cả cây thành tập quy tắc. Có kiểm thử thuộc tính: tập quy tắc dự đoán **giống hệt** cây |
| F5 | `src/explaintree/explain/counterfactual.py` | "thay đổi ít thuộc tính nhất để đổi kết quả"; có chứng minh T4 và kiểm thử đối chứng với vét cạn |

## 6. Toán và chứng minh (T1–T4, M1–M7)

Mỗi chứng minh là một file trong `docs/math/`: `T1_ig_nonneg.md`, `T2_threshold.md`,
`T3_boolean_trees.md`, `T4_counterfactual.md`, thêm `00_mo_hinh.md` (phát biểu hình thức, M1) và
`01_do_phuc_tap.md` (bảng độ phức tạp thời gian và bộ nhớ, M3).

Mỗi file chứng minh theo khung: **Phát biểu** → **Ý tưởng một câu** → **Chứng minh từng bước** →
**Ví dụ số nhỏ** → **Độ phức tạp** → **Liên hệ với code và test**.

- **T1:** IG(D, A) ≥ 0 (tính lõm của entropy hoặc Jensen) và đẳng thức khi A độc lập với nhãn trên D.
- **T2:** ngưỡng tối ưu chỉ cần xét các điểm giữa hai giá trị liên tiếp có nhãn khác nhau; độ phức tạp O(n log n) mỗi thuộc tính.
- **T3:** mọi hàm Boole n biến biểu diễn được bằng cây quyết định; có hàm cần 2ⁿ lá (ví dụ hàm chẵn lẻ). Đây cũng là kết quả cận dưới cho M7.
- **T4:** thuật toán phản thực tế bằng duyệt cây cho kết quả tối tiểu theo số thuộc tính phải thay đổi.
- Gắn nhãn mọi kết luận (M5): `[ĐÃ CHỨNG MINH]`, `[KẾT QUẢ TÍNH TOÁN]` (trên dữ liệu thử), `[NHẬN ĐỊNH CẦN KIỂM CHỨNG]`.
  Không suy rộng từ dữ liệu minh họa thành khẳng định về hiệu quả thực tế.
- Định lý kinh điển phải trích nguồn và nêu đủ giả thiết. Nguồn ưu tiên: giáo trình, mục 5.2.2, 5.2.3, 5.3, 1.2.4.
  Không chắc nguồn tồn tại thì ghi `[CẦN KIỂM TRA NGUỒN]`, tuyệt đối không bịa.

**Lean 4 (M6), thư mục `lean/`:**

- Định lý mặc định đề xuất: **T3, phần tồn tại** ("mọi hàm Boole n biến có cây quyết định"), chứng minh
  quy nạp theo n; nếu làm được thì thêm cận số lá ≤ 2ⁿ. Định lý này chỉ được chốt khi nhóm đã hỏi
  giảng viên. **Hỏi người dùng trước khi bắt đầu viết Lean.**
- Ưu tiên bản không phụ thuộc Mathlib nếu làm được, để build nhanh và dễ chạy trong CI.
- Hoàn thành chỉ khi `lake build` chạy thành công, không còn `sorry`. Chưa cài được Lean thì hướng dẫn
  người dùng cài, đừng giả vờ đã kiểm tra.

## 7. Kiểm thử (R3)

- **Đơn vị:** `tests/unit/`. Độ phủ **nhánh** của lõi `src/explaintree/` tối thiểu **85%**
  (`pytest --cov=src/explaintree --cov-branch`).
- **Đối chứng:** `tests/bruteforce/`: so lõi với vét cạn hoặc với lời giải tham chiếu trên dữ liệu nhỏ
  (ví dụ phản thực tế so với thử mọi tổ hợp; ngưỡng tối ưu so với thử mọi ngưỡng).
- **Thuộc tính (Hypothesis):** `tests/property/`, bắt buộc cho **mọi bất biến đã chứng minh**:
  IG ≥ 0; ngưỡng chỉ ở điểm biên; tập quy tắc dự đoán giống cây; phản thực tế tối tiểu; cắt tỉa
  không làm tăng số nút.
- **Đột biến (mutation testing):** chạy (ví dụ `mutmut`) trên ít nhất một module lõi (khuyến nghị `tree/`),
  ghi tỷ lệ đột biến bị phát hiện vào `experiments/results/`.
- **Kiểu tĩnh:** `mypy` chạy sạch trên `src/` và `api/`.
- **Tái lập (R4):** mọi bộ sinh ngẫu nhiên có seed cố định; `pyproject.toml` ghi số phiên bản thư viện.

## 8. Thực nghiệm (N1–N3, R5, R8, M4, M5) và phần mở rộng

- **N1:** ít nhất **3 bộ dữ liệu công khai có giấy phép** (ví dụ kho UCI; nên chọn bộ có kiểu cột khác nhau,
  có ô trống, có cột số). Đo accuracy và F1 bằng **kiểm chứng chéo 10 lần**. Ghi rõ F1 tính theo cách nào
  (macro hay weighted).
- `data/DATA_SOURCES.md`: với mỗi bộ ghi tên, URL, giấy phép (đọc từ trang nguồn), ngày tải, cột nhãn,
  số dòng, số cột, cách xử lý. **Hỏi người dùng chốt 3 bộ trước khi tải.** Không tải được thì báo để tải tay.
- **N2:** so với `DecisionTreeClassifier` của scikit-learn trên cùng chia dữ liệu. **Giải thích các khác biệt
  quan sát được** dựa trên kết quả thật (ví dụ cách chia nhánh, tiêu chí, xử lý giá trị thiếu), không viết
  những khác biệt chưa kiểm chứng.
- **N3:** `docs/math/` hoặc chương báo cáo bàn về thiên lệch dữ liệu và giới hạn khi dùng cho quyết định
  liên quan đến con người.
- **Hiệu năng (R8):** đo lặp đủ nhiều lần, báo trung vị và khoảng tứ phân vị, ghi cấu hình máy; dùng profiler
  (`cProfile`) tìm điểm nóng; trình bày **ít nhất một vòng tối ưu có số liệu trước/sau**.
- **Một lệnh chạy lại toàn bộ:** `make experiments` (gọi `experiments/run_all.py`). Số liệu trong báo cáo
  chỉ lấy từ `experiments/results/`.
- **Hướng mở rộng (đề mức khá bắt buộc làm ít nhất một hướng để đạt điểm tối đa phần sản phẩm):**
  mặc định chọn **kiểm tra công bằng theo nhóm** (so tỷ lệ dự đoán dương giữa các nhóm) trong
  `src/explaintree/eval/fairness.py`. Nhóm thuộc tính nhạy cảm chỉ dùng để kiểm toán, không dùng để dự đoán.
  Hướng khác (rừng ngẫu nhiên) chỉ làm khi người dùng yêu cầu.

## 9. Sản phẩm (R2, R6, R7)

- Kiến trúc 3 lớp tách biệt: lõi (`src/`), dịch vụ (`api/`), giao diện (`web/`). `api/` và `web/`
  **không chứa thuật toán**, chỉ gọi lõi.
- Giao diện tiếng Việt, React. Nếu có thiết kế do nhóm chọn trong `docs/ui/` thì bám theo; nếu chưa có thì
  làm giao diện sạch, đơn giản, và hỏi lại.
- Luồng chính: tải CSV → chọn cột mục tiêu → dựng cây (vẽ tương tác) → cắt tỉa (so trước/sau) →
  dự đoán một hồ sơ (đường đi + quy tắc) → phản thực tế. Mỗi kết quả kèm giải thích dễ hiểu.
- Xử lý dữ liệu sai định dạng mà không sập (R6). Có thông báo lỗi tiếng Việt.
- Chạy được bằng **một lệnh** (`docker compose up` hoặc `make run`) và README ghi rõ (R7, R4).

## 10. Quy trình kỹ thuật (R9)

- Nhánh làm việc `feature/<ten-ngan>`; không làm trực tiếp trên `main`. Gộp vào `main` qua pull request
  có ít nhất một thành viên khác duyệt (do con người làm).
- Commit nhỏ, thông điệp tiếng Anh dạng `feat(tree): add entropy`, `test(prune): add bruteforce check`,
  `docs(math): T1 proof`.
- `.github/workflows/ci.yml` tự chạy: `ruff`, `mypy`, `pytest` kèm độ phủ nhánh ≥ 85%, và `lake build`
  cho `lean/`. CI đỏ thì không được coi là xong.

## 11. Báo cáo (`report/`)

- LaTeX, 25–40 trang, theo cấu trúc Phụ lục A của giáo trình. **Nếu có `docs/PHU_LUC_A.md` thì theo file đó;
  nếu chưa có, dùng dàn ý mặc định:** 1 Mở đầu, 2 Mô hình toán, 3 Thuật toán và chứng minh, 4 Hình thức hóa Lean 4,
  5 Thiết kế phần mềm, 6 Kiểm thử, 7 Thực nghiệm, 8 Hướng mở rộng, 9 Kết luận, Phụ lục (bảng phân công,
  khai báo AI, hướng dẫn chạy lại, tài liệu tham khảo). Hỏi người dùng xem có Phụ lục A không.
- Mỗi chương một file trong `report/chapters/`; ký hiệu toán định nghĩa một chỗ trong `report/macros.tex`;
  tài liệu tham khảo ở `report/refs.bib`.
- Bảng số liệu trong báo cáo **sinh tự động** từ `experiments/results/` (không gõ tay số liệu).
- Phụ lục khai báo AI lấy từ `docs/AI_LOG.md`.

## 12. Cách làm việc với người dùng

**Trước việc lớn:** nêu kế hoạch ngắn 3–7 gạch, chờ đồng ý nếu việc ảnh hưởng nhiều file hoặc cấu trúc.
Làm theo thứ tự giai đoạn GĐ1 → GĐ4 (mục 14); xong giai đoạn nào thì báo cáo trước khi sang giai đoạn sau.

**Sau mỗi lần làm xong**, báo cáo bằng đúng 5 mục này, tiếng Việt đơn giản:

1. **Đã làm:** (1–3 câu)
2. **Bằng chứng:** lệnh đã chạy và kết quả thật
3. **Chưa xong / rủi ro:**
4. **Việc tiếp theo:**
5. **Cần bạn quyết định:** (nếu có)

**Việc con người phải quyết, không tự quyết:** chọn định lý cho Lean (chờ giảng viên), chốt 3 bộ dữ liệu,
chọn hướng mở rộng, chọn mẫu giao diện, chỗ triển khai demo.

**Giải thích để vấn đáp:** mỗi module hoàn thành phải có `GIAI_THICH.md` (tối đa 1 trang) gồm:
(a) module làm gì, kèm ví dụ đời thường; (b) một ví dụ số nhỏ chạy tay từng bước;
(c) 5 câu hỏi giảng viên có thể hỏi và câu trả lời gợi ý.

**Khai báo AI (mục 1.8 của đề):** mỗi khi bạn tạo hoặc sửa nhiều, ghi một dòng vào `docs/AI_LOG.md`:
ngày, công cụ và mô hình (Antigravity + tên mô hình), mục đích, các file bị ảnh hưởng.
Người dùng chịu trách nhiệm về tính đúng của chứng minh, mã và số liệu, nên hãy giúp họ kiểm tra:
chỉ ra những chỗ bạn **không chắc** thay vì tỏ ra tự tin.

## 13. Danh sách kiểm tra cuối (chạy trước khi nói "hoàn tất")

- [ ] `make test` xanh, độ phủ nhánh lõi ≥ 85%, `mypy` và `ruff` sạch
- [ ] Bộ kiểm thử đối chứng, thuộc tính, đột biến đã chạy, có số liệu
- [ ] `lake build` thành công, không còn `sorry`
- [ ] `make experiments` chạy lại được, số liệu trong báo cáo khớp `experiments/results/`
- [ ] Đủ 3 bộ dữ liệu, `DATA_SOURCES.md` đầy đủ nguồn, giấy phép, ngày tải
- [ ] Đủ F1–F5, T1–T4, N1–N3 (xem `docs/CHECKLIST.md`)
- [ ] Giao diện chạy bằng một lệnh, xử lý lỗi nhập liệu
- [ ] `README.md` các thư mục cập nhật, thư mục gốc sạch, không có file thừa
- [ ] `docs/AI_LOG.md` đã điền, báo cáo 25–40 trang

## 14. Định nghĩa "xong" cho từng giai đoạn

| Giai đoạn | Sản phẩm đầu ra |
|---|---|
| **GĐ1 Đề cương** | Khung thư mục + README; `docs/de_cuong.md` (2–3 trang: phát biểu bài toán, mô hình toán sơ bộ, kiến trúc, kế hoạch dữ liệu, bảng phân công) |
| **GĐ2 Lõi thuật toán** | Mô hình toán hoàn chỉnh trong `docs/math/`; lõi chạy được trên dữ liệu nhỏ; bộ test đối chứng với vét cạn |
| **GĐ3 Sản phẩm thử nghiệm** | Bản beta có giao diện; kết quả thực nghiệm sơ bộ; bản nháp báo cáo |
| **GĐ4 Hoàn thiện và bảo vệ** | Đủ hồ sơ: báo cáo PDF, mã nguồn gắn thẻ `v1.0`, sản phẩm chạy được, video demo ≤ 5 phút, slide, bảng phân công |
