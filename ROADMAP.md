# ROADMAP — Thu thập dữ liệu JLPT (Phân loại câu hỏi Hình thành từ)

> **Đề tài:** Xây dựng mô hình phân loại tự động các câu hỏi thuộc dạng Hình thành từ (Tiền tố, Hậu tố, Động từ ghép) trong đề thi tiếng Nhật JLPT  
> **Phụ trách:** Data Collection & Documentation  
> **Ngày khởi tạo:** 2026-05-06  
> **Trạng thái:** 🔄 Đang thu thập

---

## 1. Tiến độ tổng quan

| # | Luồng | Nguồn dữ liệu | Trạng thái |
|---|-------|---------------|------------|
| 2 | Từ vựng theo Level (N1–N5) | jlptsensei.com | ✅ Hoàn thành — N5(644) N4(571) N3(192) N2(99) N1(17) |
| 3 | Ngữ pháp theo Level (N1–N5) | jlptsensei.com | ✅ Hoàn thành — N5(84) N4(132) N3(182) N2(197) N1(253) |
| 4 | Câu hỏi 語形成 — đề thi JLPT thực | nihonez.com (Playwright) | ✅ Hoàn thành — 64 câu N2 từ 18 đề thi |
| 6 | Câu hỏi 語形成 bổ sung (practice) | infinitemind.jp (Playwright) | ✅ Hoàn thành — 40 câu |
| 7 | Câu hỏi 語形成 — bài tập từ vựng | jpdrills.com (Playwright) | ⚠️ Scraped nhưng 0 records — selector cần cập nhật |
| 8 | Câu hỏi 語形成 — luyện thi JLPT | migii.net (Playwright + API intercept) | 🔄 Đang phát triển — chưa có records |
| 9 | Câu hỏi 語形成 — bài kiểm tra tĩnh | biglobe.ne.jp — nifongo/kentei (static HTML) | ✅ Hoàn thành — 119 câu từ 6 bộ đề |
| 10 | Câu hỏi 語形成 — bài tập từ vựng N2 | japanesetest4you.com (static HTML) | ❌ Từ chối — dữ liệu là 文脈規定, không phải 語形成 |

**Tổng 語形成 hiện có:** ~223 câu (64 nihonez + 40 infinitemind + 119 biglobe)

- [x] **Luồng 2** — Từ vựng N1–N5
- [x] **Luồng 3** — Ngữ pháp N1–N5
- [x] **Luồng 4** — Câu hỏi 語形成 từ đề thi thực (nihonez.com)
- [x] **Luồng 6** — Câu hỏi 語形成 practice từ infinitemind.jp
- [ ] **Luồng 7** — JPDrills (cần cập nhật CSS selector)
- [ ] **Luồng 8** — Migii (cần debug API endpoint)
- [x] **Luồng 9** — biglobe.ne.jp nifongo/kentei

---

## 2. Kiến trúc & Công cụ

### 2.1 Thư viện Python sử dụng

| Thư viện | Phiên bản | Mục đích | Lý do chọn |
|----------|-----------|----------|------------|
| `requests` | ≥2.31 | HTTP GET tĩnh | Nhẹ, đủ dùng cho trang render server-side |
| `beautifulsoup4` | ≥4.12 | Parse HTML/XML | API trực quan, xử lý tốt HTML không chuẩn |
| `lxml` | ≥4.9 | Parser backend cho BS4 | Nhanh hơn html.parser, hỗ trợ XPath |
| `playwright` | ≥1.40 | Render JS (nếu cần) | Headless Chromium, xử lý SPA/dynamic content |
| `tenacity` | ≥8.2 | Retry logic | Tự động retry khi gặp lỗi mạng/rate-limit |
| `tqdm` | ≥4.66 | Progress bar | Theo dõi tiến độ khi scrape nhiều trang |
| `json` | stdlib | Serialize output | Xuất JSON chuẩn |
| `re` | stdlib | Regex | Làm sạch văn bản, xử lý ký tự đặc biệt |
| `pathlib` | stdlib | Quản lý file path | Cross-platform, thay thế os.path |
| `logging` | stdlib | Ghi log lỗi | Thay print(), dễ debug và audit |

### 2.2 Kiến trúc pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                        DS Project/                               │
│  ├── scrapers/                                                   │
│  │   ├── __init__.py                                             │
│  │   ├── base_scraper.py            # Abstract base class        │
│  │   ├── stream2_vocab.py           # Stream 2: Vocab lists      │
│  │   ├── stream3_grammar.py         # Stream 3: Grammar          │
│  │   ├── stream4_wordformation.py   # Stream 4: WF nihonez.com   │
│  │   ├── stream6_infinitemind.py    # Stream 6: WF practice      │
│  │   ├── stream7_jpdrills.py        # Stream 7: WF jpdrills.com  │
│  │   ├── stream8_migii.py           # Stream 8: WF migii.net     │
│  │   ├── stream9_biglobe.py         # Stream 9: WF biglobe       │
│  │   └── stream10_jtest4you.py      # Stream 10: jtest4you (ref) │
│  ├── utils/                                                      │
│  │   ├── __init__.py                                             │
│  │   ├── text_cleaner.py            # Normalize text             │
│  │   ├── html_parser.py             # HTML tag helpers           │
│  │   └── word_formation_labeler.py  # WF label detector          │
│  ├── data/                                                       │
│  │   ├── raw/                                                     │
│  │   │   ├── vocab/                 # Stream 2 — từ vựng         │
│  │   │   │   ├── vocab_n5.json      (644 records)                │
│  │   │   │   ├── vocab_n4.json      (571 records)                │
│  │   │   │   ├── vocab_n3.json      (192 records)                │
│  │   │   │   ├── vocab_n2.json      (99 records)                 │
│  │   │   │   └── vocab_n1.json      (17 records)                 │
│  │   │   ├── grammar/               # Stream 3 — ngữ pháp        │
│  │   │   │   ├── grammar_n5.json                                 │
│  │   │   │   ├── grammar_n4.json    (132 records)                │
│  │   │   │   ├── grammar_n3.json    (182 records)                │
│  │   │   │   ├── grammar_n2.json    (197 records)                │
│  │   │   │   └── grammar_n1.json    (253 records)                │
│  │   │   └── word_formation_question/ # Streams 4,6,7,8,9        │
│  │   │       ├── wordformation_jlptsensei.json  (64 — nihonez)   │
│  │   │       ├── wordformation_infinitemind.json (40 — practice) │
│  │   │       ├── wordformation_biglobe.json      (119 — static)  │
│  │   │       ├── wordformation_jpdrills.json      (0 — pending)  │
│  │   │       └── wordformation_migii.json         (pending)      │
│  │   └── processed/                 # Cleaned JSON (chưa dùng)   │
│  ├── logs/                          # Per-run log files           │
│  ├── requirements.txt                                             │
│  ├── main.py                        # Entry point                 │
│  └── ROADMAP.md                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Cấu trúc dữ liệu (JSON Schema)

### 3.1 Luồng 4/6/7/8/9 — Câu hỏi 語形成 (positive training examples)

> **Trường `label`** được tự động gán bởi `WordFormationLabeler` (rule-based):
> - `"prefix"` — đáp án là tiền tố (接頭辞): 名, 無, 大, 再, 超, …
> - `"suffix"` — đáp án là hậu tố (接尾辞): 集, 化, 的, 者, …
> - `"compound_verb"` — đáp án là thành tố động từ ghép (複合動詞): づらい, やすい, 直す, …
> - `"word_formation"` — nhận diện được là WF nhưng chưa phân loại được sub-type

```json
{
  "question":      "<str> — sentence with （　） blank",
  "answers":       ["<str>", "<str>", "<str>", "<str>"],
  "correctAnswer": <int 0-3, or -1 if unknown>,
  "label":         "<prefix|suffix|compound_verb|word_formation>"
}
```

**Ví dụ records:**
```json
[
  {
    "question": "歴史小説家の代表的な作品を収めた作品 （　） が発行された。",
    "answers": ["集", "族", "部", "団"],
    "correctAnswer": 0,
    "label": "suffix"
  },
  {
    "question": "この魚は骨が多くて食べ （　）。",
    "answers": ["づらい", "いたい", "おそい", "ぐるしい"],
    "correctAnswer": 0,
    "label": "compound_verb"
  },
  {
    "question": "あの映画の最後は （　） 場面として知られている。",
    "answers": ["名", "高", "良", "真"],
    "correctAnswer": 0,
    "label": "prefix"
  }
]
```

### 3.2 Luồng 2 — Từ vựng

```json
{
  "id":      "<int>",
  "word":    "<str> — từ tiếng Nhật",
  "reading": "<str> — cách đọc hiragana/katakana",
  "meaning": "<str> — nghĩa tiếng Anh",
  "level":   "<N1|N2|N3|N4|N5>"
}
```

### 3.3 Luồng 3 — Ngữ pháp

```json
{
  "id":        "<int>",
  "grammar":   "<str> — mẫu ngữ pháp, ví dụ: ～んです",
  "level":     "<n1|n2|n3|n4|n5>",
  "meaning":   "<str> — giải thích (giữ \\n cho đoạn hội thoại)",
  "structure": "<str> — cấu trúc ngữ pháp"
}
```

---

## 4. Vấn đề & Giải pháp (Thách thức kỹ thuật)

### 4.1 Đã giải quyết

| # | Thách thức | Giải pháp đã implement |
|---|-----------|----------------------|
| T1 | Trang web render bằng JavaScript (SPA) | Kiến trúc OOP: `BaseScraper.fetch()` dùng `requests`; khi cần JS chỉ cần subclass và override `fetch()` bằng Playwright |
| T2 | Thẻ `<ruby>/<rt>` trong câu hỏi | Hàm `ruby_to_kanji_only()` strip `<rt>/<rp>` furigana, giữ lại base kanji |
| T3 | nihonez.com render bằng JavaScript | `WordFormationScraper` dùng Playwright: `page.goto()` → click Practice Mode → `page.content()` |
| T4 | Rate limiting / IP block | `BaseScraper.polite_sleep()`: random delay; `@retry` với `tenacity` retry 3 lần |
| T5 | Cấu trúc HTML khác nhau giữa nihonez.com pages | Filter theo `question_type_slug == "word-formation"` từ AJAX response |
| T6 | Ký tự `\n` trong giải thích ngữ pháp bị strip | Tách `clean_text()` (xóa `\n`) và `clean_grammar_text()` (giữ `\n`) |
| T7 | Encoding tiếng Nhật (EUC-JP, Shift-JIS) | `BaseScraper.fetch(encoding="utf-8")` khai báo tường minh; `chardet` fallback |
| T8 | Blank marker không đồng nhất (`_____`, `（　）`, `〔　〕`, `(  )`) | `normalize_blank_marker()` chuẩn hóa tất cả về `（　）`, bao gồm `〔[^〕]*〕` dùng trên biglobe |
| T9 | Đáp án đúng không có trong DOM nihonez.com | Submit blank → WP AJAX `submit_jlpt_test` → server trả về `correct_answer` 1-indexed |
| T10 | biglobe.ne.jp dùng XHTML → `XMLParsedAsHTMLWarning` | `warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)` trong stream9 |
| T11 | `BaseScraper` tự append `stream_name` vào `output_dir` | Đổi `Path(output_dir) / self.stream_name` → `Path(output_dir)` — caller truyền đúng path |

### 4.2 Lỗi phát sinh — Stream 2 & 3

| # | Lỗi | Nguyên nhân gốc | Cách fix |
|---|-----|----------------|----------|
| B5 | URL template sai: `jlpt-nn5-vocabulary-list` | `jlpt-n{level_lower}` + `level_lower="n5"` → double "n" | Đổi template thành `jlpt-{level_lower}` |
| B6 | `reading` chứa `"abiruあびる"` | `jl-td-vr` cell chứa cả romaji và hiragana | Chỉ lấy `reading_td.select_one("p").get_text()` |
| B7 | `grammar` lấy nhầm romaji | Selector `td:nth-child(2)` nhầm cột | Dùng `td.jl-td-gj` cho grammar, `td.jl-td-gm` cho meaning |
| B8 | `structure` field trống | Selector `div.jl-grammar-formation` không tồn tại | Dùng `div#usage table.usage` |
| B9 | `meaning` có boilerplate "Toggle all hints!" | Boilerplate từ `div#examples` | Filter explicit noise strings khi build meaning text |

### 4.3 Nguồn bị từ chối

| Nguồn | Lý do |
|-------|-------|
| japanesetest4you.com (stream 10) | Câu hỏi là 文脈規定 (điền từ theo ngữ cảnh), không phải 語形成. `_all_short_morphemes()` nhận sai do kana ngắn (えらい, くどい, ロッカー). 94/97 records là false positive. |
| tanosuke.com | Không có nội dung quiz — chỉ là landing page |
| jlptsensei.com (WF) | Đã dùng cho stream 2/3; không có định dạng quiz 語形成 |

---

## 5. Hướng dẫn chạy Script

### 5.1 Cài đặt môi trường

```bash
# Tạo virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Cài dependencies
pip install -r requirements.txt

# Cài Playwright (Luồng 4, 6, 7, 8)
playwright install chromium
```

### 5.2 File `requirements.txt`

```
requests>=2.31.0
beautifulsoup4>=4.12.0
lxml>=4.9.0
playwright>=1.40.0
tenacity>=8.2.0
tqdm>=4.66.0
chardet>=5.2.0
```

### 5.3 Chạy từng luồng

```bash
# === LUỒNG 2 — Từ vựng (jlptsensei.com) ===
# Output: data/raw/vocab/vocab_{level}.json
python main.py --stream 2 --level N5
python main.py --stream 2 --level N4
python main.py --stream 2 --level N3
python main.py --stream 2 --level N2
python main.py --stream 2 --level N1


# === LUỒNG 3 — Ngữ pháp (jlptsensei.com) ===
# Output: data/raw/grammar/grammar_{level}.json
python main.py --stream 3 --level N5
python main.py --stream 3 --level N4
python main.py --stream 3 --level N3
python main.py --stream 3 --level N2
python main.py --stream 3 --level N1

# Không fetch detail pages (nhanh hơn):
python main.py --stream 3 --level N4 --no-details


# === LUỒNG 4 — Câu hỏi 語形成 từ đề thi JLPT thực (nihonez.com) ===
# Yêu cầu: playwright install chromium
# Output: data/raw/word_formation_question/wordformation_n2.json
python main.py --stream 4 --level N2
python main.py --stream 4 --level N1


# === LUỒNG 6 — Câu hỏi 語形成 practice từ infinitemind.jp ===
# Yêu cầu: playwright install chromium
# Output: data/raw/word_formation_question/wordformation_infinitemind.json
python main.py --stream 6


# === LUỒNG 7 — Câu hỏi 語形成 từ jpdrills.com ===
# Yêu cầu: playwright install chromium
# Chạy diagnostic trước để kiểm tra CSS selector:
python main.py --stream 7 --diagnostic
# Output: data/raw/word_formation_question/wordformation_jpdrills.json
python main.py --stream 7


# === LUỒNG 8 — Câu hỏi 語形成 từ Migii JLPT (migii.net) ===
# Yêu cầu: playwright install chromium
# Chạy diagnostic trước để tìm API URL:
python main.py --stream 8 --diagnostic
# Output: data/raw/word_formation_question/wordformation_migii.json
python main.py --stream 8


# === LUỒNG 9 — Câu hỏi 語形成 từ biglobe nifongo/kentei ===
# Static HTML — không cần Playwright
# Output: data/raw/word_formation_question/wordformation_biglobe.json
python main.py --stream 9
```

### 5.4 Output

```
data/raw/
  vocab/                    ← Stream 2
  grammar/                  ← Stream 3
  word_formation_question/  ← Streams 4, 6, 7, 8, 9
logs/scraper_YYYYMMDD_HHMMSS.log
```

---

## 6. Nhật ký thay đổi (Changelog)

| Ngày | Cập nhật |
|------|----------|
| 2026-05-06 | Khởi tạo ROADMAP.md; tạo skeleton: `base_scraper.py`, `stream2_vocab.py`, `stream3_grammar.py`, `utils/` |
| 2026-05-06 | **Hoàn thiện Luồng 2 & 3**: Scrape 644 từ N5. Scrape 84 grammar N5 kèm detail pages. Fix bug B1–B5 (double-n URL, reading lẫn romaji, wrong column selectors, structure div sai, boilerplate noise). |
| 2026-05-06 | **Thêm Luồng 4 + WordFormationLabeler**: `stream4_wordformation.py` (Playwright, nihonez.com, 問題３). Tìm đáp án qua WP AJAX `submit_jlpt_test`. Kết quả: **64 câu N2** từ 18 đề thi 2016–2025. |
| 2026-05-07 | **Thêm Luồng 6**: `stream6_infinitemind.py` (Playwright). Đáp án trích từ `「quoted_word」` trong giải thích. LCP fallback cho động từ chia. Kết quả: **40 câu N2**. |
| 2026-05-07 | **Cập nhật WordFormationLabeler**: Bổ sung SUFFIXES/PREFIXES N1-N2. Loại bỏ Luồng 5 (negative examples). |
| 2026-05-08 | **Thêm Luồng 7 (JPDrills), 8 (Migii), 9 (biglobe), 10 (JTest4You)**: Tạo scrapers tương ứng. Luồng 9 biglobe: **119 câu** từ 6 bộ đề tĩnh XHTML. Luồng 10 từ chối (文脈規定, không phải 語形成). |
| 2026-05-08 | **Scrape Luồng 2 N1–N4**: vocab_n4(571), vocab_n3(192), vocab_n2(99), vocab_n1(17). |
| 2026-05-08 | **Scrape Luồng 3 N2–N4**: grammar_n4(132), grammar_n3(182), grammar_n2(197). N1 đang chạy. |
| 2026-05-08 | **Tổ chức lại `data/raw/`**: Từ `stream{N}/` → 3 thư mục theo loại: `vocab/`, `grammar/`, `word_formation_question/`. Cập nhật `output_dir` trong `main.py` và sửa `base_scraper.py` (bỏ auto-append `stream_name`). |

---

*Tài liệu này được cập nhật trong suốt quá trình phát triển.*
