# Khung sườn báo cáo đề tài

**Đề tài (dự kiến):** Nghiên cứu và Phát triển Hệ thống Sinh câu hỏi Cá nhân hóa Hỗ trợ Ôn tập JLPT — Tập trung dạng bài **Cấu tạo từ** (語形成 / Word Formation)

**Mục đích tài liệu này:** Khung mục lục và gợi ý nội dung từng phần để viết báo cáo tiến độ, báo cáo đồ án hoặc luận văn. Điều chỉnh độ sâu theo quy định giảng viên (số trang, số chương bắt buộc).

**Ánh xạ dữ liệu dự án:** Số liệu và pipeline thực tế nằm trong `REPORT.md`, `ROADMAP.md`, `WEB_SCRAPING_REPORT.md`; mã nguồn thu thập: `main.py`, `scrapers/`, `utils/word_formation_labeler.py`; thử nghiệm phân loại: `src_model_htt_classifier/`.

---

## Hướng dẫn chọn loại báo cáo


| Loại báo cáo                        | Nhấn mạnh phần nào                                                                                                  |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Báo cáo tiến độ (giữa kỳ)**       | Mở đầu + Chương 1 (rút gọn) + Chương 4 đầy đủ + Chương 5 (thiết kế + kết quả sơ bộ) + Kết luận (hạn chế + kế hoạch) |
| **Báo cáo đồ án / tốt nghiệp**      | Đủ các chương 1–8; Chương 6–7 theo mức độ đã hoàn thành thực tế                                                     |
| **Bài báo / báo cáo kỹ thuật ngắn** | Tóm tắt + Chương 4 (dữ liệu) + Chương 5 (mô hình) + Kết luận                                                        |


**Gợi ý thứ tự viết nhanh:** Chương 4 → Chương 5 (có bằng chứng trong repo) → Chương 1 (mục tiêu, phạm vi) → Abstract cuối cùng.

---

## Phần mở đầu (trước Chương 1)

- **Trang bìa** — Tên trường/khoa, tên đề tài đầy đủ, họ tên, mã sinh viên, giảng viên hướng dẫn, năm học.
- **Lời cam đoan** — Theo mẫu của trường (nếu có).
- **Lời cảm ơn** — Tùy quy định.
- **Mục lục** — Chương, mục, phụ lục; danh mục hình ảnh/bảng biểu (nếu có).
- **Danh mục từ viết tắt** — Ví dụ: JLPT, NLP, WF, API, SPA, v.v.
- **Tóm tắt (Abstract)** — Khoảng 150–250 từ (hoặc theo quy định): (1) Vấn đề; (2) Phương pháp (phân loại + sinh câu hỏi + học thích ứng); (3) Dữ liệu; (4) Kết quả đạt được hoặc dự kiến; (5) Đóng góp.

**Tóm tắt tiếng Việt (nếu cần song ngữ):** *(điền sau khi khóa phạm vi: cấp JLPT ưu tiên, có/không prototype.)*

---

## Chương 1 — Đặt vấn đề và tổng quan

1. **Bối cảnh** — Chương trình đào tạo kỹ sư CNTT định hướng thị trường Nhật Bản (ví dụ HEDSPI); JLPT là yêu cầu; vai trò phần thi Từ vựng (Moji-Goi).
2. **Vấn đề thực tiễn** — Dạng **Cấu tạo từ** (tiền tố, hậu tố, động từ ghép) đòi hỏi hiểu biết ngữ nghĩa, tỷ lệ sai thường cao; thiếu công cụ nhận diện **điểm yếu theo cá nhân** và lộ trình ôn tập phù hợp.
3. **Câu hỏi nghiên cứu / mục tiêu** — *(điền theo đề tài đã duyệt, ví dụ:)* *Làm thế nào xây dựng pipeline NLP gồm đánh giá, phân tích điểm yếu và sinh câu hỏi cho dạng WF trong phạm vi một cấp độ JLPT?*
4. **Phạm vi và giới hạn** — Chỉ dạng WF (không bao phủ toàn bộ JLPT); cấp độ ưu tiên (ví dụ N3); phạm vi triển khai phần mềm trong báo cáo này (có/không đầy đủ UI, chỉ backend, v.v.).
5. **Đóng góp dự kiến** — Pipeline thu thập và chuẩn hóa dữ liệu; mô hình phân loại vi mô; (nếu có) nguyên mẫu sinh câu hỏi / hệ thống ôn tập thích ứng.
6. **Cấu trúc báo cáo** — Đoạn ngắn mô tả nội dung từng chương tiếp theo.

---

## Chương 2 — Cơ sở lý thuyết và tài liệu liên quan

1. **JLPT và dạng bài 語形成** — Định nghĩa; ví dụ minh họa ba nhánh: 接頭辞 (tiền tố), 接尾辞 (hậu tố), 複合動詞 (động từ ghép).
2. **Học thích ứng (Adaptive Learning)** — Bài kiểm tra chẩn đoán; theo dõi năng lực; điều chỉnh nội dung theo lỗ hổng kiến thức.
3. **NLP cho tiếng Nhật** — Tokenization / phân tích hình thái (MeCab, SudachiPy, v.v.) nếu báo cáo có bước tiền xử lý hoặc trích đặc trưng.
4. **Phân loại văn bản** — Phương pháp truyền thống so với embedding / fine-tuning; xử lý **mất cân bằng lớp** (quan trọng với `compound_verb` ít mẫu).
5. **Sinh dữ liệu / sinh câu hỏi** — Template + kho morpheme so với LLM có ràng buộc; kiểm soát **độ khó** và **phạm vi từ vựng–ngữ pháp theo level**.
6. **Tổng quan hệ thống tương tự** — Ứng dụng JLPT, app từ vựng; so sánh ngắn với hướng tiếp cận của đề tài.

---

## Chương 3 — Phân tích yêu cầu và thiết kế hệ thống

1. **Tác nhân và kịch bản sử dụng** — Người học (ví dụ trình độ N3); làm bài chẩn đoán; xem phân tích điểm yếu theo nhóm WF; nhận bài tập cá nhân hóa.
2. **Yêu cầu chức năng** — Đánh giá đầu vào; phân tích lỗ hổng theo nhãn WF; sinh hoặc tuyển câu hỏi theo mục tiêu; (tùy chọn) lưu tiến độ, thống kê theo thời gian.
3. **Yêu cầu phi chức năng** — Hiệu năng; khả năng mở rộng nguồn dữ liệu; thực hành thu thập lịch sự (delay, tôn trọng robots.txt / điều khoản nguồn nếu áp dụng).
4. **Kiến trúc tổng thể** — Luồng: *Dữ liệu → Tiền xử lý → Phân loại → Phân tích hồ sơ người học → Sinh câu hỏi → Giao diện hoặc API*.

```mermaid
flowchart LR
  subgraph data [DataLayer]
    Raw[RawJSON]
    Proc[Preprocess]
  end
  subgraph models [Models]
    Clf[Classifier]
    Gen[Generator]
  end
  subgraph app [Application]
    Diag[Diagnostic]
    Rec[Recommendation]
  end
  Raw --> Proc
  Proc --> Clf
  Clf --> Rec
  Rec --> Gen
  Gen --> Diag
```



1. **Thiết kế dữ liệu** — Tham chiếu schema trong `ROADMAP.md` / `REPORT.md`:
  - Câu hỏi WF: `question`, `answers`, `correctAnswer`, `label` (`prefix` | `suffix` | `compound_verb` | `word_formation`).
  - Từ vựng: `word`, `reading`, `meaning`, `level`.
  - Ngữ pháp: `grammar`, `level`, `meaning`, `structure`.

---

## Chương 4 — Thu thập và xây dựng tập dữ liệu

*(Bám sát kết quả hiện có trong `REPORT.md`, `ROADMAP.md`.)*

1. **Mục tiêu tập dữ liệu** — Phục vụ huấn luyện/đánh giá mô hình phân loại; làm **kho tham chiếu theo cấp độ** cho bước sinh câu hỏi có kiểm soát phạm vi kiến thức.
2. **Nguồn và luồng thu thập** — Tóm tắt các stream: 2 (từ vựng jlptsensei), 3 (ngữ pháp jlptsensei), 4 (đề thi thực nihonez), 6 (infinitemind), 9 (biglobe); 7–8 nếu đã hoàn thành. Công cụ: `requests` + BeautifulSoup; Playwright khi cần JavaScript. Entry: `main.py`.
3. **Tiền xử lý** — Chuẩn hóa ký hiệu chỗ trống (`normalize_blank_marker` trong `utils/text_cleaner.py`); xử lý ruby (`utils/html_parser.py`); gán nhãn rule-based (`utils/word_formation_labeler.py`).
4. **Thống kê** — *(cập nhật từ `REPORT.md` khi viết báo cáo chính thức)* Ví dụ tham chiếu: tổng record từ vựng/ngữ pháp/WF; phân bố nhãn WF; tỷ lệ có `correctAnswer`.
5. **Chất lượng và hạn chế** — Quy mô tập WF; mất cân bằng lớp; nguồn bị loại (ví dụ không đúng dạng 語形成); vocab N1/N2 hạn chế trên một số nguồn.
6. **Đạo đức và pháp lý dữ liệu** — Mục đích nghiên cứu; không phân phối lại dữ liệu thô trái quy định nguồn hoặc trường.

---

## Chương 5 — Mô hình phân loại (Classification)

### 5.1 Mục tiêu và phát biểu bài toán

- **Mục tiêu chương**: xây mô hình nhận diện chính xác kiểu câu hỏi WF để phục vụ 2 việc: (1) phân tích điểm yếu người học theo nhóm kiến thức, (2) kiểm định hậu kiểm cho module sinh câu hỏi ở Chương 6.
- **Bài toán chính**: phân loại đa lớp với nhãn `prefix` | `suffix` | `compound_verb`.
- **Dữ liệu thực tế** có thêm nhãn `word_formation` (không xác định được vi mô). Cần nêu rõ chiến lược xử lý:
  - **Cách A (khuyến nghị)**: loại `word_formation` khỏi train chính, chỉ dùng cho kiểm thử độ phủ hậu kiểm.
  - **Cách B**: giữ làm lớp thứ 4 nếu muốn mô hình “không chắc chắn” (sẽ giảm độ sắc nét khi phân biệt 3 lớp mục tiêu).

### 5.2 Thiết lập dữ liệu cho thí nghiệm

1. **Nguồn dữ liệu đầu vào**: hợp nhất các file WF trong `data/raw/word_formation_question/`.
2. **Tiền xử lý văn bản**:
  - chuẩn hóa blank marker về `（　）`;
  - bỏ furigana trong lựa chọn đáp án;
  - chuẩn hóa Unicode (NFKC nếu cần), loại khoảng trắng thừa.
3. **Xây dựng input cho mô hình** (chọn 1 hoặc kết hợp):
  - `question` thuần;
  - `question + [SEP] + correct_choice`;
  - `question + 4 lựa chọn` (mô hình hiểu tương quan distractor).
4. **Quy tắc lọc mẫu**:
  - bỏ record thiếu đáp án (`correctAnswer = -1`) khi train supervised;
  - kiểm tra trùng lặp câu giữa các nguồn để giảm leak.
5. **Mất cân bằng lớp**:
  - dùng `class_weight`, hoặc oversampling lớp hiếm;
  - báo cáo cả hỗ trợ mẫu từng lớp để tránh ảo giác accuracy cao.

### 5.3 Thiết kế thực nghiệm

**Mục tiêu phần này**: cho thấy mô hình cải thiện bao nhiêu so với baseline và ổn định đến mức nào.

1. **Thiết lập baseline**
  - Baseline 1: Rule-based (`WordFormationLabeler`) như mốc kỹ thuật.
  - Baseline 2: TF-IDF + Linear SVM / Logistic Regression.
2. **Mô hình đề xuất** (tùy mức đã làm trong notebook):
  - mô hình embedding + classifier tuyến tính;
  - hoặc fine-tune transformer Nhật ngữ (nếu dữ liệu đủ và có tài nguyên).
3. **Chiến lược chia tập**
  - train/val/test (ví dụ 70/15/15 hoặc 80/10/10);
  - ưu tiên stratified split theo nhãn;
  - nếu tập nhỏ, bổ sung k-fold để tăng độ tin cậy.
4. **Siêu tham số cần báo cáo**
  - vectorizer: ngram range, min_df, max_features;
  - mô hình: C, penalty, learning rate, batch size, epochs;
  - random seed để tái lập kết quả.

### 5.4 Chỉ số đánh giá và lý do chọn

- **Accuracy**: dễ hiểu tổng quan, nhưng không đủ với dữ liệu lệch lớp.
- **Macro-F1**: chỉ số chính vì cân bằng tầm quan trọng giữa lớp phổ biến và lớp hiếm.
- **Per-class Precision/Recall/F1**: bắt buộc để thấy lớp nào yếu (đặc biệt `compound_verb`).
- **Confusion Matrix**: minh họa cặp nhầm lẫn điển hình (`prefix` ↔ `suffix`).

> Gợi ý viết trong báo cáo: “Trong bối cảnh dữ liệu chưa cân bằng hoàn toàn, Macro-F1 được chọn làm tiêu chí tối ưu chính thay vì chỉ dựa trên Accuracy.”

### 5.5 Kết quả thực nghiệm (mẫu bố cục để điền)

**Bảng 5.1 — So sánh mô hình**


| Mô hình         | Accuracy | Macro-F1 | F1-prefix | F1-suffix | F1-compound_verb |
| --------------- | -------- | -------- | --------- | --------- | ---------------- |
| Rule-based      | ...      | ...      | ...       | ...       | ...              |
| TF-IDF + SVM    | ...      | ...      | ...       | ...       | ...              |
| Mô hình đề xuất | ...      | ...      | ...       | ...       | ...              |


**Hình 5.1 — Confusion matrix của mô hình tốt nhất**  
*(Đặt hình và mô tả ngắn: nhóm nhầm nhiều nhất, nguyên nhân ngôn ngữ học.)*

### 5.6 Phân tích lỗi (Error Analysis)

Nên trình bày tối thiểu 3 nhóm lỗi:

1. **Lỗi nhập nhằng ngữ nghĩa tiền tố/hậu tố**
  Ví dụ câu cần tri thức từ vựng ghép cụ thể, không chỉ dựa pattern hình thái.
2. **Lỗi do ngữ cảnh câu chưa đủ mạnh**
  Đáp án đúng phụ thuộc collocation hoặc domain knowledge.
3. **Lỗi do dữ liệu nhãn chưa sạch hoàn toàn**
  Các bản ghi `word_formation` hoặc câu khó gán sub-type làm nhiễu học.

**Mẫu bảng 5.2 — Nhật ký lỗi**


| Câu hỏi | Nhãn thật | Nhãn dự đoán | Nguyên nhân | Hướng xử lý |
| ------- | --------- | ------------ | ----------- | ----------- |
| ...     | ...       | ...          | ...         | ...         |


### 5.7 Kết luận chương 5

- Tóm tắt mô hình tốt nhất và lý do chọn.
- Nêu mức độ sẵn sàng dùng mô hình làm “bộ phân tích điểm yếu” trong hệ thích ứng.
- Liên kết sang Chương 6: classifier sẽ làm bộ lọc chất lượng cho câu hỏi được sinh.

---

## Chương 6 — Mô hình / quy trình sinh câu hỏi (Generation)

### 6.1 Mục tiêu và yêu cầu đầu ra

Mỗi câu hỏi sinh ra phải thỏa đồng thời:

1. **Đúng định dạng WF**: một vị trí trống rõ ràng, 4 phương án, 1 đáp án đúng.
2. **Đúng nhóm mục tiêu**: `prefix` hoặc `suffix` hoặc `compound_verb` theo nhu cầu cá nhân hóa.
3. **Đúng cấp độ JLPT**: từ vựng/ngữ pháp nằm trong phạm vi level đang ôn (ví dụ N3).
4. **Đủ khả năng phân hóa**: distractor hợp lý, không quá dễ hoặc quá đánh đố.

### 6.2 Kiến trúc pipeline sinh câu hỏi

```mermaid
flowchart LR
  UserProfile[UserProfile]
  Weakness[WeaknessEstimator]
  Constraint[LevelConstraint]
  Generator[QuestionGenerator]
  PostCheck[PostValidation]
  OutputSet[PersonalizedSet]

  UserProfile --> Weakness
  Weakness --> Constraint
  Constraint --> Generator
  Generator --> PostCheck
  PostCheck --> OutputSet
```



- **UserProfile**: lưu lịch sử làm bài, tỷ lệ sai theo nhãn.
- **WeaknessEstimator**: tính trọng số ưu tiên từng nhóm WF.
- **LevelConstraint**: tạo ràng buộc từ kho từ vựng/ngữ pháp theo level.
- **QuestionGenerator**: sinh câu mới (template-based hoặc LLM).
- **PostValidation**: kiểm tra định dạng + classifier + rule-based trước khi xuất.

### 6.3 Phương pháp sinh câu hỏi

#### 6.3.1 Hướng 1: Template-based (nên có làm baseline)

- Xây template theo từng nhãn:
  - `prefix`: [prefix] + gốc từ;
  - `suffix`: gốc từ + [suffix];
  - `compound_verb`: V-stem + thành tố ghép (`〜直す`, `〜やすい`, `〜づらい`...).
- Sinh distractor bằng tập ứng viên cùng loại hình thái, khác ngữ nghĩa.
- Ưu điểm: kiểm soát cao, dễ giải thích, ít lỗi format.
- Nhược điểm: đa dạng ngữ cảnh hạn chế.

#### 6.3.2 Hướng 2: LLM-constrained generation

- Prompt gồm: mục tiêu nhãn, level, danh sách từ/grammar được phép, số câu cần sinh.
- Bắt buộc LLM trả JSON theo schema cố định.
- Hậu kiểm bắt buộc:
  - kiểm tra schema;
  - classifier dự đoán đúng nhãn mục tiêu với ngưỡng tin cậy;
  - lọc từ ngoài level;
  - loại câu trùng hoặc gần trùng dữ liệu gốc.

> Khuyến nghị viết báo cáo: dù chọn LLM, vẫn giữ template-based làm baseline để so sánh chất lượng và chi phí.

### 6.4 Cơ chế cá nhân hóa theo điểm yếu

1. **Tính điểm yếu theo nhãn**
  - `errorRate_label = sai_label / tổng_câu_label`.
2. **Ánh xạ sang tỷ lệ sinh**
  - Ví dụ người học sai `suffix` 80%, `compound_verb` 50%, `prefix` 20%  
   thì bộ 20 câu mới có thể phân bổ `suffix: 10`, `compound_verb: 6`, `prefix: 4`.
3. **Điều chỉnh độ khó**
  - mức cơ bản: từ phổ biến, ngữ cảnh trực diện;
  - mức nâng cao: distractor gần nghĩa, ngữ cảnh dài hơn.
4. **Vòng lặp cập nhật**
  - sau mỗi phiên học, cập nhật hồ sơ lỗi và phân bổ lại đề luyện.

### 6.5 Hậu kiểm chất lượng câu hỏi sinh (Quality Gate)

Thiết lập pipeline kiểm duyệt nhiều tầng:

1. **Kiểm tra hình thức**
  - đủ 4 lựa chọn, có duy nhất 1 đáp án đúng, có ký hiệu blank chuẩn.
2. **Kiểm tra ngôn ngữ**
  - không lỗi Unicode, không ký tự rác, câu hoàn chỉnh.
3. **Kiểm tra nhãn**
  - classifier từ Chương 5 dự đoán đúng nhãn mục tiêu.
4. **Kiểm tra level**
  - từ chính nằm trong kho level mục tiêu; câu vượt level bị hạ điểm hoặc loại.
5. **Kiểm tra trùng lặp**
  - so với tập đã học và tập gốc (string similarity / embedding similarity).

**Mẫu bảng 6.1 — Tỷ lệ qua kiểm duyệt**


| Bước kiểm duyệt | Số câu vào | Số câu đạt | Tỷ lệ đạt |
| --------------- | ---------- | ---------- | --------- |
| Format check    | ...        | ...        | ...       |
| Label check     | ...        | ...        | ...       |
| Level check     | ...        | ...        | ...       |
| Dedup check     | ...        | ...        | ...       |


### 6.6 Đánh giá module sinh câu hỏi

Nên đánh giá ở 2 lớp:

1. **Đánh giá tự động**
  - Validity rate (tỷ lệ câu hợp lệ sau hậu kiểm);
  - Label consistency (tỷ lệ đúng nhãn);
  - Level compliance (tỷ lệ đúng cấp độ).
2. **Đánh giá chuyên gia/người học**
  - Mẫu 50–100 câu được chấm theo thang 1–5:
    - tính tự nhiên câu;
    - độ phù hợp đáp án;
    - độ phù hợp cấp độ.
  - Nếu có điều kiện, đo tác động học tập: điểm sau luyện tập cá nhân hóa so với trước đó.

### 6.7 Rủi ro và biện pháp giảm thiểu

- **Rủi ro 1**: câu sinh đúng format nhưng sai ngữ nghĩa.  
**Giảm thiểu**: thêm vòng chấm thủ công theo lô + rule collocation.
- **Rủi ro 2**: classifier hậu kiểm chưa đủ mạnh với lớp hiếm.  
**Giảm thiểu**: ưu tiên cải thiện F1 lớp hiếm ở Chương 5 trước khi dùng production.
- **Rủi ro 3**: lệch level do kho từ chưa đầy đủ.  
**Giảm thiểu**: mở rộng từ điển chuẩn level và khóa danh sách từ cấm.

### 6.8 Kết luận chương 6

- Trình bày mức độ hoàn thành thực tế (đã có pipeline đầy đủ, hay mới dừng ở thiết kế + prototype).
- Nêu rõ tiêu chí “sẵn sàng triển khai”: tỷ lệ hợp lệ tối thiểu, độ nhất quán nhãn, và phản hồi người học/chuyên gia.
- Liên kết tự nhiên sang Chương 7 (thử nghiệm tích hợp hệ thống với người dùng).

---

## Chương 7 — Tích hợp hệ thống và đánh giá người dùng

*(Nếu có prototype hoặc kế hoạch thử nghiệm.)*

1. **Kiến trúc triển khai** — Stack (web/API/notebook demo).
2. **Luồng người dùng** — Chẩn đoán → hiển thị điểm yếu → bài tập được gợi ý/sinh.
3. **Thử nghiệm** — Quy mô người tham gia; khảo sát hoặc so sánh trước/sau (nếu có).

---

## Chương 8 — Kết luận và hướng phát triển

1. **Tóm tắt kết quả** — Đối chiếu với mục tiêu Chương 1.
2. **Hạn chế** — Dữ liệu, mô hình, phạm vi triển khai sản phẩm.
3. **Hướng phát triển** — Hoàn thiện stream 7–8; bổ sung từ điển (ví dụ JMdict); mở rộng WF theo cấp độ; triển khai ổn định; mở rộng sang dạng bài JLPT khác.

---

## Phụ lục (gợi ý)

- **Phụ lục A** — Mẫu JSON một vài record (WF, từ vựng, ngữ pháp).
- **Phụ lục B** — Hình ảnh: kiến trúc, confusion matrix, giao diện (nếu có).
- **Phụ lục C** — Danh sách nguồn URL (nếu được phép và cần thiết).
- **Tài liệu tham khảo** — Theo chuẩn trường (IEEE, Harvard, Vancouver, v.v.).

---

## Checklist trước khi nộp

- Đã đồng bộ mọi con số trong Chương 4 với `REPORT.md` bản mới nhất.
- Đã nêu rõ phạm vi cấp JLPT (N2/N3/…) và phần chưa làm (Generation, app).
- Abstract khớp với kết luận; từ viết tắt định nghĩa đủ.
- Hình/bảng có chú thích và được trích dẫn trong phần chính.

---

*Tệp được tạo để hỗ trợ soạn thảo báo cáo; không thay thế quy định định dạng của nhà trường.*