# BÁO CÁO KỸ THUẬT: THU THẬP DỮ LIỆU JLPT
## Web Scraping Report — Hệ thống phân loại câu hỏi Hình thành từ tiếng Nhật

**Phụ trách:** Data Engineering  
**Ngày báo cáo:** 2026-05-06  
**Phiên bản:** 1.0  
**Trạng thái:** Hoàn thành

---

## 1. Giới thiệu

### 1.1 Mục đích

Báo cáo này mô tả toàn bộ quá trình thiết kế, triển khai và vận hành pipeline thu thập dữ liệu phục vụ đề tài:

> **Xây dựng mô hình phân loại tự động các câu hỏi dạng Hình thành từ (語形成) trong đề thi JLPT** — phân loại thành ba nhóm: Tiền tố (接頭辞), Hậu tố (接尾辞), Động từ ghép (複合動詞).

Dữ liệu được thu thập qua ba luồng độc lập (Stream 2, 3, 4), phục vụ cả giai đoạn tiền xử lý từ vựng/ngữ pháp lẫn việc xây dựng tập training chuyên biệt cho bài toán phân loại hình thành từ.

### 1.2 Phạm vi

| Luồng | Nguồn | Loại dữ liệu | Mục đích |
|-------|-------|-------------|---------|
| Stream 2 | jlptsensei.com | Từ vựng N1–N5 | Enrichment corpus |
| Stream 3 | jlptsensei.com | Ngữ pháp N1–N5 | Enrichment corpus |
| Stream 4 | nihonez.com | Câu hỏi 語形成 từ đề thi thực JLPT N2 | **Tập training chính** |

---

## 2. Kiến trúc hệ thống

### 2.1 Tech Stack

| Thư viện | Phiên bản | Vai trò | Lý do chọn |
|----------|-----------|---------|-----------|
| `requests` | ≥ 2.31 | HTTP GET tĩnh (Stream 2, 3) | Nhẹ, đủ cho server-side rendering |
| `beautifulsoup4` + `lxml` | ≥ 4.12 / ≥ 4.9 | Parse HTML | API trực quan; `lxml` nhanh hơn `html.parser` 3–5× |
| `playwright` | ≥ 1.40 | Headless Chromium (Stream 4) | Duy nhất xử lý được SPA + WordPress AJAX |
| `tenacity` | ≥ 8.2 | Retry logic tự động | Decorator `@retry` xử lý `ConnectionError`/`Timeout` |
| `tqdm` | ≥ 4.66 | Progress bar | Theo dõi tiến độ khi scrape nhiều trang |

### 2.2 Kiến trúc pipeline

```
┌──────────────────────────────────────────────────────────────┐
│                    DS Project/                                │
│  scrapers/                                                    │
│  ├── base_scraper.py       ← Abstract base: fetch, retry,    │
│  │                            polite_sleep, save_json         │
│  ├── stream2_vocab.py      ← requests + BS4, auto-paginate   │
│  ├── stream3_grammar.py    ← requests + BS4, detail pages    │
│  └── stream4_wordformation.py ← Playwright + WP AJAX         │
│                                                               │
│  utils/                                                       │
│  ├── text_cleaner.py       ← clean_text, normalize_blank     │
│  ├── html_parser.py        ← ruby tag handling               │
│  └── word_formation_labeler.py ← Rule-based WF classifier    │
│                                                               │
│  data/raw/                                                    │
│  ├── stream2/vocab_n5.json                                    │
│  ├── stream3/grammar_n5.json                                  │
│  └── stream4/wordformation_n2.json   ← tập training chính    │
└──────────────────────────────────────────────────────────────┘
```

### 2.3 Lý do chọn Playwright cho Stream 4

nihonez.com sử dụng WordPress với custom plugin `jlpt_test`. Toàn bộ câu hỏi được inject vào DOM thông qua JavaScript sau khi trang load. `requests` chỉ nhận được HTML shell rỗng. Playwright với headless Chromium là giải pháp duy nhất có thể:

1. Thực thi JavaScript đầy đủ
2. Gửi `fetch()` request đến WordPress AJAX endpoint từ trong browser context (same-origin — bắt buộc để nonce hợp lệ)
3. Nhận response JSON chứa đáp án đúng

---

## 3. Quy trình triển khai chi tiết

### 3.1 Stream 2 — Thu thập từ vựng (jlptsensei.com)

**Phân tích cấu trúc DOM:**
- URL mẫu: `https://jlptsensei.com/jlpt-{level}-vocabulary-list/page/{n}/`
- Mỗi hàng từ vựng nằm trong `tr.jl-row`
- Từ: `td.jl-td-w`, Reading: `td.jl-td-vr > p`, Meaning: `td.jl-td-vm`

**Quy trình:**
```
Fetch trang 1 → Đếm tổng số trang từ pagination →
Vòng lặp pages → Parse từng hàng tr.jl-row →
clean_text() → Tích lũy records → save_json()
```

**Vấn đề & Giải pháp:**

| Bug | Nguyên nhân | Fix |
|-----|------------|-----|
| URL tạo ra `jlpt-nn5` (double "n") | Template `jlpt-n{level}` với `level="n5"` | Đổi thành `jlpt-{level}` |
| `reading` chứa `"abiruあびる"` (romaji + kana lẫn) | Cell `jl-td-vr` chứa cả text node (romaji) lẫn `<p>` (hiragana) | Chỉ lấy `td.select_one("p").get_text()` |

---

### 3.2 Stream 3 — Thu thập ngữ pháp (jlptsensei.com)

**Phân tích cấu trúc DOM:**
- Danh sách: `td.jl-td-gj` (grammar pattern), `td.jl-td-gm` (meaning)
- Detail page: `div#usage table.usage` (structure), `div#examples` (examples)

**Quy trình:**
```
Fetch danh sách → Parse grammar + meaning per row →
Nếu scrape_details=True: fetch từng detail page →
Lấy structure từ div#usage table.usage →
clean_grammar_text() (giữ \n cho dialogue) → save_json()
```

**Vấn đề & Giải pháp:**

| Bug | Nguyên nhân | Fix |
|-----|------------|-----|
| `grammar` lấy nhầm romaji | Selector `td:nth-child(2)` nhầm cột | Dùng class selector `td.jl-td-gj` |
| `structure` trống ("") | Selector `div.jl-grammar-formation` không tồn tại | Dùng `div#usage table.usage` (confirmed qua DevTools) |
| `meaning` chứa boilerplate UI | `div#examples` có text "Toggle all hints!" | Filter explicit noise strings |

---

### 3.3 Stream 4 — Thu thập câu hỏi 語形成 (nihonez.com) *(Luồng chính)*

Đây là luồng phức tạp nhất, gặp nhiều thách thức kỹ thuật nhất.

#### Bước 1: Discovery — Tìm URL đề thi

```python
# Fetch tĩnh trang index (không cần Playwright)
resp = requests.get("https://nihonez.com/jlpt-n2-test/")
soup = BeautifulSoup(resp.text, "lxml")
exam_urls = [a["href"] for a in soup.select("a[href*='past-test']")]
# → 18 exam URLs (N2, 2016–2025)
```

#### Bước 2: Load exam page qua Playwright

```python
test_url = f"{exam_url}?start=test&mode=real"
page.goto(test_url, wait_until="networkidle")
# → 107 div.question-container loaded in DOM
```

#### Bước 3: Lấy đáp án đúng qua WordPress AJAX *(giải pháp then chốt)*

Đây là bước khó nhất. `div.answer` trong DOM luôn rỗng — đáp án đúng được lưu **hoàn toàn server-side**, không nhúng vào HTML. Giải pháp: submit toàn bộ câu hỏi với đáp án trống (`answers: {}`), server trả về JSON chứa `correct_answer` cho mỗi câu.

```javascript
// Chạy từ trong browser context (Playwright page.evaluate)
const formData = new FormData();
formData.append("action",   "submit_jlpt_test");
formData.append("security", jlptTestData.nonce);       // WP nonce
formData.append("test_id",  document.getElementById("test_id").value);
formData.append("answers",  JSON.stringify({}));        // blank → get all answers
formData.append("mode",     "real");

const response = await fetch(jlptTestData.ajaxurl, {
    method: "POST", body: formData, credentials: "same-origin"
});
// Response: {
//   "success": true,
//   "data": {
//     "question_results": {
//       "9204": {
//         "correct_answer": "4",
//         "question_type_slug": "word-formation",
//         ...
//       }
//     }
//   }
// }
```

> **Lý do phải dùng `page.evaluate()`:** WordPress nonce bị ràng buộc `same-origin`. Gọi từ ngoài (requests/curl) sẽ bị trả về `{"success":false}`. Chỉ có thể gọi từ trong browser context Playwright đang giữ session.

#### Bước 4: Filter câu hỏi 語形成

```python
wf_ids = [
    qid for qid, data in q_results.items()
    if data["question_type_slug"] == "word-formation"
]
# N2: 3–5 câu/đề thi (Q11–Q15)
# N1: 0 câu — N1 không có section 語形成
```

#### Bước 5: Parse HTML câu hỏi

```python
# Question text
q_text = soup.select_one("div.question-content").get_text()
# → "駅の北側には、住宅（　　　）が広がっている。"

# Answer choices (có thể chứa ruby tags)
choices = soup.select("label.answer-choice span.choice-text-furigana")
answers = [ruby_to_kanji_only(str(span)) for span in choices]
# → ["枠", "界", "面", "街"]

# Correct answer (1-indexed → 0-indexed)
correct_idx = int(ajax_result[qid]["correct_answer"]) - 1
# → 3  (street/town: 住宅街)
```

#### Bước 6: Auto-labeling bằng `WordFormationLabeler`

```python
label = WordFormationLabeler().detect(answers)
# ["否", "反", "非", "不"]  → "prefix"        (4/4 in PREFIXES)
# ["づらい", "いたい", ...]  → "compound_verb"
# ["集", "族", "部", "団"]  → "suffix"
# ["枠", "界", "面", "街"]  → "word_formation" (fallback)
```

---

## 4. Quản lý lỗi & Đối phó Anti-bot

### 4.1 Retry Logic

```python
# base_scraper.py — áp dụng cho mọi HTTP request
@retry(
    stop=stop_after_attempt(3),
    wait=wait_random(min=1, max=3),
    retry=retry_if_exception_type((ConnectionError, Timeout))
)
def fetch(self, url: str, encoding: str = "utf-8") -> Response:
    ...
```

### 4.2 Polite Crawling

```python
def polite_sleep(self, min_s: float = 1.0, max_s: float = 3.0) -> None:
    time.sleep(random.uniform(min_s, max_s))
```

Delay ngẫu nhiên 1–3 giây giữa mỗi request để tránh rate-limiting và giảm tải server nguồn.

### 4.3 Encoding

```python
# Khai báo tường minh UTF-8 để tránh lỗi với CJK characters
resp = requests.get(url)
resp.encoding = "utf-8"
```

### 4.4 Ruby Tag Handling

HTML tiếng Nhật thường chứa `<ruby><rt>` (furigana). Hai chiến lược tùy ngữ cảnh:

```python
# Trong question text: GIỮ nguyên ruby để hiển thị đúng cho người dùng
normalize_ruby_html(html)
# → "食べ<ruby>難<rt>にく</rt></ruby>い"

# Trong answer choices: CHỈ lấy kanji/kana chính (để labeler và ML hoạt động)
ruby_to_kanji_only(html)
# → "難"
```

### 4.5 Blank Marker Normalization

```python
normalize_blank_marker(text)
# "食べ_____"     → "食べ（　）"
# "食べ(  )"      → "食べ（　）"
# "食べ（　　　）" → "食べ（　）"
```

---

## 5. Thống kê dữ liệu

### 5.1 Tổng quan

| Luồng | File output | Số records | Tỷ lệ thành công |
|-------|------------|-----------|-----------------|
| Stream 2 | `data/raw/stream2/vocab_n5.json` | **644** | ~100% (auto-paginate) |
| Stream 3 | `data/raw/stream3/grammar_n5.json` | **84** | ~100% (detail pages) |
| Stream 4 | `data/raw/stream4/wordformation_n2.json` | **64** | 100% (18/18 exams) |
| **Tổng** | | **792** | |

### 5.2 Stream 4 — Phân tích chi tiết

**Phân bố label (tự động gán):**

| Label | Số câu | Tỷ lệ | Mô tả |
|-------|--------|-------|-------|
| `word_formation` | 47 | 73.4% | WF xác nhận, sub-type không xác định |
| `prefix` | 10 | 15.6% | Tiền tố: 不, 未, 再, 諸, ... |
| `suffix` | 6 | 9.4% | Hậu tố: 式, 風, 観, 的, ... |
| `compound_verb` | 1 | 1.6% | Động từ ghép: づらい, やすい, ... |

> **Lưu ý về label `word_formation`:** Đây là nhãn fallback — câu hỏi đã được xác nhận là dạng hình thành từ (bởi `question_type_slug == "word-formation"` từ server), nhưng rule-based labeler không đủ ngữ liệu để phân loại sub-type (cần ≥ 3/4 morpheme khớp với bộ từ điển). Các câu này vẫn hợp lệ là positive examples.

**Phân bố đáp án đúng:**

| Vị trí | Số câu | Tỷ lệ |
|--------|--------|-------|
| Đáp án 1 (index 0) | 17 | 26.6% |
| Đáp án 2 (index 1) | 12 | 18.8% |
| Đáp án 3 (index 2) | 19 | 29.7% |
| Đáp án 4 (index 3) | 16 | 25.0% |

Phân bố tương đối đồng đều → không có bias về vị trí đáp án đúng trong đề thi JLPT thực.

**Nguồn dữ liệu theo năm:**

| Kỳ thi | Số câu WF |
|--------|-----------|
| 2016 (Jul + Dec) | 10 |
| 2017 (Jul + Dec) | 10 |
| 2018 (Jul + Dec) | 8 |
| 2019 (Jul + Dec) | 6 |
| 2020 (Dec) | 3 |
| 2021 (Jul + Dec) | 6 |
| 2022 (Jul + Dec) | 6 |
| 2023 (Jul + Dec) | 6 |
| 2024 (Jul + Dec) | 6 |
| 2025 (Jul) | 3 |

> Exams trước 2018 có 5 câu WF/đề; từ 2018 trở đi giảm còn 3 câu — phản ánh thay đổi format đề thi JLPT thực tế.

### 5.3 JSON Schema

**Stream 4 — câu hỏi 語形成 (schema chính):**

```json
{
  "question":      "駅の北側には、住宅（　）が広がっている。",
  "answers":       ["枠", "界", "面", "街"],
  "correctAnswer": 3,
  "label":         "suffix"
}
```

**Stream 2 — từ vựng:**

```json
{
  "id": 1,
  "word": "浴びる",
  "reading": "あびる",
  "meaning": "to bathe, to shower",
  "level": "N5"
}
```

**Stream 3 — ngữ pháp:**

```json
{
  "id": 1,
  "grammar": "ちゃいけない・じゃいけない",
  "level": "n5",
  "meaning": "must not do (spoken Japanese)",
  "structure": ""
}
```

---

## 6. Thách thức kỹ thuật nổi bật

### T1 — Đáp án đúng không có trong DOM

**Vấn đề:** `div.answer` trong mỗi `div.question-container` hoàn toàn rỗng. Click vào radio input không kích hoạt AJAX call nào. Inspect DevTools cũng không thấy response nào cập nhật DOM.

**Quá trình điều tra:**
1. Đọc source `take-test-script.js` (49 KB) — phát hiện function `sendSubmission()` POST đến `/wp-admin/admin-ajax.php`
2. Xác nhận response chứa `correct_answer` (1-indexed) cho mỗi `question_id`
3. Thử gọi trực tiếp bằng `requests` → `{"success": false}` vì thiếu WordPress nonce và session cookie
4. Giải pháp: dùng `page.evaluate()` để gọi `fetch()` từ trong browser context Playwright → same-origin, nonce hợp lệ

**Kết quả:** Lấy được đáp án đúng cho toàn bộ 107 câu/đề thi trong một lần gọi AJAX.

### T2 — N1 không có section 語形成

**Phát hiện:** Tất cả 10 đề thi N1 trả về 0 records. Điều tra AJAX response cho thấy không có `question_type_slug: "word-formation"` trong N1.

**Kết luận:** Format đề thi JLPT N1 không bao gồm section 語形成 (問題３). Section này chỉ có ở N2. Điều này nhất quán với cấu trúc đề thi JLPT chính thức: N1 có 問題1 (漢字読み), 問題2 (文脈規定), 問題3 (言い換え類義), 問題4 (用法) — không có Hình thành từ.

### T3 — Rule-based labeler bị false positive với 2-char jukugo

**Vấn đề ban đầu:** `["弱点", "過失", "飢饉", "落第"]` trả về `"word_formation"` thay vì `None`. Heuristic `_all_short_morphemes` coi mọi string ≤ 3 ký tự là morpheme đơn.

**Fix:**

```python
# Trước: bất kỳ kanji ≤ 3 ký tự đều pass
# Sau: CHỈ chấp nhận 1-char kanji HOẶC pure kana ≤ 5 ký tự
def _all_short_morphemes(self, answers):
    single_kanji = sum(1 for a in answers if _RE_KANJI.match(a) and len(a) == 1)
    pure_kana    = sum(1 for a in answers if _RE_KANA.match(a) and len(a) <= 5)
    return (single_kanji + pure_kana) >= self.MATCH_THRESHOLD
```

---

## 7. Kết luận & Hướng phát triển

### 7.1 Kết quả đạt được

- Pipeline 3 luồng hoạt động ổn định, có retry logic và polite crawling
- **64 câu hỏi 語形成 N2** từ đề thi JLPT thực (2016–2025) — tập training positive examples chính
- Mỗi record có đầy đủ: question text, 4 answer choices (clean, không ruby), correct answer index (0–3), và label tự động
- Phân bố đáp án đúng cân bằng (không bias vị trí)

### 7.2 Hạn chế hiện tại

| # | Hạn chế | Mức độ ảnh hưởng |
|---|---------|----------------|
| L1 | 73.4% records có label `word_formation` (sub-type không xác định) | Cao — cần cải thiện trước khi train model phân loại sub-type |
| L2 | Chỉ 64 positive examples — nhỏ cho deep learning | Trung bình — đủ cho ML truyền thống, cần augmentation cho DL |
| L3 | Chưa có negative examples (câu hỏi không phải WF) | Cao — cần bổ sung để train binary classifier |

### 7.3 Hướng phát triển

**Ưu tiên 1 — Cải thiện labeling:**
- Mở rộng bộ từ điển `PREFIXES`/`SUFFIXES` dựa trên phân tích manual các câu `word_formation` hiện có (annotation 10–15 câu để bootstrap)
- Hoặc tích hợp MeCab/SudachiPy để phân tích hình thái từ và tự động xác định sub-type

**Ưu tiên 2 — Thu thập negative examples:**
- Stream 4 đã có infrastructure — có thể lấy thêm câu hỏi loại `contextually-defined-expressions`, `paraphrases` từ cùng source nihonez.com để làm negative examples

**Ưu tiên 3 — Mở rộng dataset:**
- Scrape thêm N3/N4 từ các nguồn khác (N3 có thể có 語形成 dạng đơn giản hơn)
- Data augmentation: hoán đổi distractor, paraphrase question stem bằng LLM

---

*Báo cáo được soạn thảo dựa trên kết quả thực tế từ pipeline đã chạy thành công ngày 2026-05-06.*
