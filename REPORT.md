# Báo cáo Thu thập Dữ liệu JLPT

**Đề tài:** Xây dựng mô hình phân loại tự động câu hỏi dạng Hình thành từ (語形成) trong đề thi JLPT  
**Giai đoạn:** Thu thập & Tiền xử lý dữ liệu  
**Ngày hoàn thành:** 2026-05-08  

---

## 1. Tổng quan

Mục tiêu của giai đoạn này là xây dựng tập dữ liệu huấn luyện cho bài toán phân loại câu hỏi Hình thành từ (語形成) trong đề thi tiếng Nhật JLPT. Dữ liệu được chia thành 3 nhóm chính:

| Nhóm | Mục đích | Số lượng |
|------|----------|----------|
| Từ vựng (Vocab) | Ngữ cảnh tham chiếu theo cấp độ | 1.523 records |
| Ngữ pháp (Grammar) | Ngữ cảnh tham chiếu theo cấp độ | 848 records |
| Câu hỏi 語形成 | Dữ liệu huấn luyện chính | 223 records |
| **Tổng cộng** | | **2.594 records** |

---

## 2. Dữ liệu thu thập được

### 2.1 Từ vựng — Stream 2 (jlptsensei.com)

| Cấp độ | Số từ | Ghi chú |
|--------|-------|---------|
| N5 | 644 | Đầy đủ |
| N4 | 571 | Đầy đủ |
| N3 | 192 | Đầy đủ |
| N2 | 99 | Hạn chế — jlptsensei.com yêu cầu đăng ký cho nội dung nâng cao |
| N1 | 17 | Hạn chế — tương tự N2 |
| **Tổng** | **1.523** | |

**Schema:**
```json
{
  "id":      1,
  "word":    "食べる",
  "reading": "たべる",
  "meaning": "to eat",
  "level":   "N5"
}
```

**Lưu trữ:** `data/raw/vocab/vocab_{level}.json`

---

### 2.2 Ngữ pháp — Stream 3 (jlptsensei.com)

| Cấp độ | Số mẫu | Có `meaning` | Có `structure` |
|--------|--------|-------------|----------------|
| N5 | 84 | 84 (100%) | 0 (0%) |
| N4 | 132 | 132 (100%) | 118 (89%) |
| N3 | 182 | 182 (100%) | 155 (85%) |
| N2 | 197 | 197 (100%) | 163 (83%) |
| N1 | 253 | 253 (100%) | 154 (61%) |
| **Tổng** | **848** | **848 (100%)** | **590 (70%)** |

> **Ghi chú:** Trường `structure` (cấu trúc ngữ pháp) không có ở N5 vì trang jlptsensei.com không cung cấp bảng formation cho cấp N5. Từ N4 trở lên `structure` được lấy từ `div#usage table.usage`.

**Schema:**
```json
{
  "id":        1,
  "grammar":   "〜んです",
  "level":     "n5",
  "meaning":   "used to explain or seek explanation\n[plain form] + んです",
  "structure": "Verb (plain form) + んです\nAdj (plain form) + んです"
}
```

**Lưu trữ:** `data/raw/grammar/grammar_{level}.json`

---

### 2.3 Câu hỏi 語形成 — Streams 4, 6, 9

#### Tổng hợp theo nguồn

| Nguồn | Stream | Phương pháp | Số câu | Ghi chú |
|-------|--------|-------------|--------|---------|
| nihonez.com | 4 | Playwright + WP AJAX | 64 | Đề thi JLPT thực (2016–2025) |
| infinitemind.jp | 6 | Playwright + DOM parse | 40 | Bài tập luyện N2 |
| biglobe.ne.jp | 9 | Static HTML (requests) | 119 | 6 bộ đề nifongo/kentei |
| jpdrills.com | 7 | Playwright | 0 | CSS selector cần cập nhật |
| **Tổng** | | | **223** | |

#### Phân bố nhãn (label)

| Nguồn | prefix | suffix | compound_verb | word_formation | Tổng |
|-------|--------|--------|---------------|----------------|------|
| nihonez.com | 31 | 31 | 2 | 0 | 64 |
| infinitemind.jp | 20 | 11 | 9 | 0 | 40 |
| biglobe.ne.jp | 26 | 57 | 28 | 8 | 119 |
| **Tổng** | **77 (35%)** | **99 (44%)** | **39 (17%)** | **8 (4%)** | **223** |

> **Nhận xét:** Phân bố nhãn tương đối cân bằng giữa `prefix` và `suffix`. `compound_verb` chiếm ~17% — thấp hơn thực tế thi vì một số nguồn ít câu loại này. 8 records nhãn `word_formation` (không xác định được sub-type) sẽ cần xem xét thủ công.

#### Tỷ lệ có đáp án đúng

**220/223 records (98%)** có trường `correctAnswer` hợp lệ (0–3). 3 records còn lại (`correctAnswer = -1`) đến từ biglobe khi trang không cung cấp key đáp án cho một số câu trong bộ đề.

**Schema:**
```json
{
  "question":      "この魚は骨が多くて食べ（　）。",
  "answers":       ["づらい", "いたい", "おそい", "ぐるしい"],
  "correctAnswer": 0,
  "label":         "compound_verb"
}
```

**Lưu trữ:** `data/raw/word_formation_question/wordformation_{source}.json`

---

## 3. Chi tiết kỹ thuật từng luồng

### 3.1 Stream 2 — Từ vựng (jlptsensei.com)

- **Phương pháp:** `requests` + `BeautifulSoup`, auto-paginate
- **Selector chính:** `table.jl-table-list tr` → `td.jl-td-vw` (word), `td.jl-td-vr p` (reading), `td.jl-td-vm` (meaning)
- **Xử lý đặc biệt:** `reading` lấy từ thẻ `<p>` con bên trong `jl-td-vr` để tránh lẫn romaji
- **Giới hạn:** N1/N2 chỉ có ~17/99 records do jlptsensei.com giới hạn nội dung cấp cao sau đăng ký

### 3.2 Stream 3 — Ngữ pháp (jlptsensei.com)

- **Phương pháp:** `requests` + `BeautifulSoup`, 2 bước: list page → detail page
- **List page selector:** `td.jl-td-gj` (grammar), `td.jl-td-gm` (meaning tóm tắt)
- **Detail page selector:** `div#usage table.usage` cho `structure`; `div#meaning` cho `meaning` đầy đủ
- **Xử lý đặc biệt:** `clean_grammar_text()` giữ lại ký tự `\n` (khác `clean_text()`) để bảo toàn cấu trúc ví dụ hội thoại

### 3.3 Stream 4 — 語形成 từ nihonez.com (Playwright)

- **Phương pháp:** Playwright headless Chromium → navigate → click "Practice Mode" → intercept HTML
- **Lấy đáp án đúng:** Submit form rỗng tới WordPress AJAX endpoint `submit_jlpt_test` (nonce từ `jlptTestData.nonce`) → response JSON chứa `correct_answer` (1-indexed) cho toàn bộ câu
- **Selector câu hỏi:** `div.question-content` cho question text; `label.answer-choice span.choice-text-furigana` cho đáp án
- **Kết quả:** 64 câu từ 18 đề thi N2 năm 2016–2025. N1 không có section 語形成 → bỏ qua

### 3.4 Stream 6 — 語形成 từ infinitemind.jp (Playwright)

- **Phương pháp:** Playwright → render quiz → parse DOM text line-by-line
- **Lấy đáp án đúng:** Trích từ đoạn giải thích dạng `「quoted_word」` (AYS Quiz plugin không embed đáp án trong DOM attribute)
- **Xử lý đặc biệt:** `_match_answer()` dùng LCP (Longest Common Prefix) để khớp động từ chia (`そこなう` ↔ `そこねた`)
- **Kết quả:** 40 câu từ Vol 1 và Vol 5

### 3.5 Stream 7 — 語形成 từ jpdrills.com (Playwright)

- **Phương pháp:** Playwright → render vocabulary quiz set
- **Trạng thái:** 0 records — CSS selector trong `stream7_jpdrills.py` cần được cập nhật lại bằng `--diagnostic` mode
- **Hướng xử lý:** Chạy `python main.py --stream 7 --diagnostic` để dump DOM, sau đó cập nhật dict `_SEL` trong `scrapers/stream7_jpdrills.py`

### 3.6 Stream 8 — 語形成 từ Migii (Playwright + Network Intercept)

- **Phương pháp:** Playwright intercept network request → bắt API JSON response
- **Trạng thái:** Đang phát triển — cần chạy `python main.py --stream 8 --diagnostic` để xác định đúng API endpoint
- **Hướng xử lý:** Kiểm tra `data/debug/migii_api_responses.json` → cập nhật `_Q_KEY`, `_ANS_KEY`, `_COR_KEY` trong `scrapers/stream8_migii.py`

### 3.7 Stream 9 — 語形成 từ biglobe.ne.jp (Static HTML)

- **Phương pháp:** `requests` + `BeautifulSoup`, parse XHTML tĩnh
- **Cấu trúc trang:** 6 bộ đề (`gss.html`, `gs2s.html`, ..., `gs6s.html`), mỗi bộ có trang câu hỏi và trang đáp án
- **Selector câu hỏi:** `<dl class="t4">` → cặp `<dt>/<dd>` xen kẽ
- **Selector đáp án:** `<td class="c0">` theo thứ tự xuất hiện trong trang đáp án
- **Xử lý đặc biệt:**
  - `ruby_to_kanji_only()`: strip `<rt>/<rp>` furigana, giữ base kanji
  - `normalize_blank_marker()`: chuẩn hóa `〔 &nbsp; 〕` → `（　）`
  - `warnings.filterwarnings("ignore", XMLParsedAsHTMLWarning)`: tắt cảnh báo XHTML
- **Kết quả:** 119/120 câu (1 câu thiếu do định dạng không chuẩn trong bộ đề 3)

---

## 4. Thách thức kỹ thuật & Giải pháp

### 4.1 JavaScript rendering

**Vấn đề:** nihonez.com, infinitemind.jp, jpdrills.com render nội dung hoàn toàn bằng JS — `requests` chỉ trả về HTML rỗng.

**Giải pháp:** Sử dụng Playwright (headless Chromium). Kiến trúc `BaseScraper` cho phép subclass override `fetch()` mà không ảnh hưởng logic core. Stream 4/6/7/8 đều kế thừa và override method này.

---

### 4.2 Đáp án không có trong DOM (nihonez.com)

**Vấn đề:** `div.answer` luôn rỗng trong HTML — đáp án chỉ được điền sau khi user submit.

**Giải pháp:** Submit form rỗng tới WordPress AJAX action `submit_jlpt_test` với `nonce` trích từ `jlptTestData` object trong page script. Server trả về JSON `{"correct_answer": [3, 1, 2, ...]}` (1-indexed) cho toàn bộ câu trong đề.

---

### 4.3 Blank marker không đồng nhất

**Vấn đề:** Mỗi nguồn dùng ký hiệu blank khác nhau:

| Nguồn | Ký hiệu |
|-------|---------|
| nihonez.com | `（　）` |
| infinitemind.jp | `____` hoặc `（　）` |
| biglobe.ne.jp | `〔　〕` (full-width brackets) |
| japanesetest4you.com | `_____` |

**Giải pháp:** Hàm `normalize_blank_marker()` trong `utils/text_cleaner.py` chuẩn hóa tất cả về `（　）`:
```python
text = re.sub(r"_+", "（　）", text)
text = re.sub(r"[(（][\s　]*[)）]", "（　）", text)
text = re.sub(r"〔[^〕]*〕", "（　）", text)
```

---

### 4.4 Furigana trong câu hỏi

**Vấn đề:** HTML câu hỏi chứa `<ruby>漢字<rt>かんじ</rt></ruby>` — nếu dùng `.get_text()` trực tiếp sẽ ra `漢字かんじ` (dính liền).

**Giải pháp:** Hàm `ruby_to_kanji_only()` trong `utils/html_parser.py` decompose `<ruby>` tag: xóa toàn bộ `<rt>/<rp>`, giữ lại text base.

---

### 4.5 XHTML gây XMLParsedAsHTMLWarning

**Vấn đề:** biglobe.ne.jp phục vụ trang với MIME type XHTML; BeautifulSoup cảnh báo khi parse bằng `lxml`.

**Giải pháp:** Thêm `warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)` ở module level trong `stream9_biglobe.py`.

---

### 4.6 BaseScraper tự append stream_name vào output_dir

**Vấn đề:** Sau khi tổ chức lại thư mục `data/raw/` theo 3 category, `BaseScraper.__init__` vẫn tự append `self.stream_name` (ví dụ `stream3`) vào path → file lưu sai vào `data/raw/grammar/stream3/`.

**Giải pháp:** Đổi `self.output_dir = Path(output_dir) / self.stream_name` → `self.output_dir = Path(output_dir)` trong `base_scraper.py`. Caller trong `main.py` giờ chịu trách nhiệm truyền đúng path.

---

### 4.7 Nguồn bị từ chối — japanesetest4you.com

**Vấn đề:** 94/97 records từ stream 10 là false positive. `WordFormationLabeler._all_short_morphemes()` nhận sai vì:
- Kana ngắn ≤5 ký tự bao gồm cả tính từ thông thường (えらい, くどい, ずるい) chứ không chỉ compound-verb ending
- Câu hỏi dạng điền từ vựng vào ngữ cảnh (文脈規定), không phải chèn hình vị (語形成)

**Kết quả:** Xóa output, giữ lại scraper code. Nguồn không phù hợp với bài toán.

---

## 5. Phân tích chất lượng dữ liệu

### 5.1 Điểm mạnh

- **Độ đa dạng nguồn:** 3 nguồn độc lập cho 語形成 → giảm bias từ một nguồn đơn lẻ
- **Đáp án đúng cao:** 98% records có `correctAnswer` hợp lệ → đủ để huấn luyện supervised learning
- **Nhãn tự động chất lượng tốt:** `WordFormationLabeler` dùng blank-position context để phân biệt prefix/suffix chính xác; 96% records có nhãn cụ thể (không phải `word_formation`)
- **Chuẩn hóa nhất quán:** Tất cả blank marker về `（　）`, furigana đã strip, encoding UTF-8

### 5.2 Hạn chế & Rủi ro

| Hạn chế | Mức độ | Giải pháp đề xuất |
|---------|--------|-------------------|
| N1/N2 vocab quá ít (17/99) | Trung bình | Bổ sung từ JMdict hoặc Jisho API |
| N5 grammar thiếu `structure` | Thấp | Không ảnh hưởng bài toán chính |
| `compound_verb` chiếm thấp (17%) | Trung bình | Bổ sung từ jpdrills (khi fix selector) hoặc Migii |
| 8 records nhãn `word_formation` chưa rõ sub-type | Thấp | Gán thủ công hoặc bỏ qua |
| Stream 7/8 chưa có dữ liệu | Trung bình | Fix diagnostics → tăng thêm ~50–200 records |

### 5.3 So sánh kích thước tập dữ liệu 語形成

| Tập | Số câu | Có nhãn | Có đáp án |
|-----|--------|---------|-----------|
| Train candidate | 223 | 223 (100%) | 220 (98%) |
| Sau khi loại `word_formation` | 215 | 215 (100%) | ~212 (98%) |

> Với 223 records, tập dữ liệu đủ để thực hiện fine-tuning hoặc few-shot classification. Để huấn luyện deep learning model từ đầu cần bổ sung thêm từ stream 7 và 8.

---

## 6. Cấu trúc thư mục đầu ra

```
data/raw/
├── vocab/
│   ├── vocab_n5.json     644 records
│   ├── vocab_n4.json     571 records
│   ├── vocab_n3.json     192 records
│   ├── vocab_n2.json      99 records
│   └── vocab_n1.json      17 records
├── grammar/
│   ├── grammar_n5.json    84 records
│   ├── grammar_n4.json   132 records
│   ├── grammar_n3.json   182 records
│   ├── grammar_n2.json   197 records
│   └── grammar_n1.json   253 records
└── word_formation_question/
    ├── wordformation_jlptsensei.json     64 records  (Stream 4)
    ├── wordformation_infinitemind.json   40 records  (Stream 6)
    ├── wordformation_jpdrills.json        0 records  (Stream 7 — pending)
    └── wordformation_biglobe.json       119 records  (Stream 9)
```

---

## 7. Hướng phát triển tiếp theo

1. **Fix Stream 7 (JPDrills):** Chạy `python main.py --stream 7 --diagnostic` → cập nhật `_SEL` dict → kỳ vọng thêm ~50–100 records
2. **Fix Stream 8 (Migii):** Chạy `python main.py --stream 8 --diagnostic` → kiểm tra `data/debug/migii_api_responses.json` → cập nhật API key constants
3. **Bổ sung vocab N1/N2:** Tích hợp JMdict XML hoặc Jisho public API cho từ vựng cấp cao
4. **Làm sạch 8 records `word_formation`:** Gán nhãn thủ công hoặc cải thiện `_guess_from_context()` trong `WordFormationLabeler`
5. **Tiền xử lý:** Tokenize, lemmatize, tách morpheme bằng MeCab/fugashi chuẩn bị cho bước feature engineering

---

*Báo cáo được tạo tự động dựa trên kết quả thực tế của pipeline thu thập dữ liệu.*
