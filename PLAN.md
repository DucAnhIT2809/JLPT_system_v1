# PLAN — Thiết kế hệ thống ứng dụng (Web + Hồ sơ người học + Đề xuất ôn tập)

**Đề tài:** Hệ thống sinh câu hỏi cá nhân hóa hỗ trợ ôn JLPT — dạng **Cấu tạo từ (語形成)**  
**Trạng thái hiện tại:** Pipeline dữ liệu + mô hình AI (phân loại) đã có trong repo.  
**Phạm vi tài liệu này:** Phần còn lại — **giao diện web**, **logic phân tích người học**, **cơ sở dữ liệu**, **đề xuất bài tập**.

**Phiên bản:** 1.0  
**Ngày:** 2026-05-13

---

## 1. Tóm tắt điều hành

Hệ thống hoàn chỉnh gồm 4 lớp:

| Lớp | Trạng thái | Ghi chú |
|-----|------------|---------|
| Thu thập & chuẩn hóa dữ liệu | Đã có | `scrapers/`, `utils/`, báo cáo trong `REPORT.md` |
| Mô hình AI | Đã có (notebook) | BERT 3 lớp (prefix/suffix/compound_verb); BERT 2 lớp (WF vs không-WF) |
| **Backend + DB + logic cá nhân hóa** | **Cần làm** | Tài liệu này |
| **Giao diện web** | **Cần làm** | Tài liệu này |

Luồng người dùng mục tiêu:

```mermaid
flowchart TD
  Register[Đăng ký / Chọn level JLPT]
  Diag[Bài kiểm tra chẩn đoán WF]
  Analyze[Phân tích hồ sơ điểm yếu]
  Plan[Đề xuất bộ bài ôn cá nhân]
  Practice[Luyện tập + ghi nhận kết quả]
  Update[Cập nhật hồ sơ và đề xuất lại]

  Register --> Diag
  Diag --> Analyze
  Analyze --> Plan
  Plan --> Practice
  Practice --> Update
  Update --> Plan
```

---

## 2. Phạm vi chức năng (Feature list)

### 2.1 MVP — Bắt buộc cho đồ án / demo

| ID | Tính năng | Mô tả |
|----|-----------|--------|
| F01 | Đăng ký / đăng nhập | Tài khoản người học (email + mật khẩu hoặc SSO trường nếu có) |
| F02 | Thiết lập hồ sơ cơ bản | Chọn cấp JLPT mục tiêu (N5–N1), ngày thi dự kiến (tùy chọn) |
| F03 | Bài chẩn đoán đầu vào | Bộ ~15–25 câu WF cố định hoặc ngẫu nhiên có stratify theo nhãn |
| F04 | Làm bài & chấm điểm | Hiển thị câu MCQ 4 lựa chọn, lưu từng lần trả lời |
| F05 | Dashboard điểm yếu | Biểu đồ tỷ lệ sai theo `prefix` / `suffix` / `compound_verb` |
| F06 | Đề xuất bài ôn | Sinh/tuyển bộ câu nhắm nhóm yếu (có trọng số) |
| F07 | Phiên luyện tập | Làm bài được đề xuất, cập nhật hồ sơ sau phiên |
| F08 | Quản lý ngân hàng câu hỏi | Import JSON từ pipeline scrape vào DB |

### 2.2 Mở rộng (nên có nếu còn thời gian)

| ID | Tính năng | Mô tả |
|----|-----------|--------|
| F09 | Sinh câu mới (Generation) | Gọi module sinh câu + hậu kiểm classifier |
| F10 | Theo dõi tiến bộ theo thời gian | Biểu đồ error rate theo tuần / theo nhãn |
| F11 | Gợi ý từ vựng liên quan | Từ xuất hiện trong câu sai, chưa thuộc level |
| F12 | Gợi ý ngữ pháp liên quan | Mẫu ngữ pháp khớp với câu sai (rule/lookup) |
| F13 | Admin | CRUD câu hỏi, xem thống kê hệ thống |
| F14 | Xuất báo cáo PDF | Báo cáo điểm yếu cho GV / sinh viên |

### 2.3 Ngoài phạm vi (phiên bản sau)

- Ôn toàn bộ JLPT (đọc hiểu, nghe, kanji đọc, v.v.)
- Gamification, leaderboard
- Mobile app native

---

## 3. Trả lời câu hỏi thiết kế cốt lõi

### 3.1 Phân tích hồ sơ người học — lưu gì?

Hồ sơ người học **không chỉ** là “sai nhãn nào”, mà gồm **3 tầng** (ưu tiên giảm dần):

| Tầng | Tên | Lưu gì | Mục đích |
|------|-----|--------|----------|
| **T1 — Bắt buộc** | Năng lực WF theo nhãn | `error_rate`, `attempt_count`, `last_attempt_at` cho `prefix`, `suffix`, `compound_verb` | Đề xuất bài ôn chính (đúng đề tài) |
| **T2 — Bổ sung** | Từ vựng yếu (liên quan) | Từ/kanji trong **câu đã sai** hoặc **đáp án đã chọn sai**, chưa nằm trong “từ đã thuộc” | Gợi ý ôn từ song song, không thay thế T1 |
| **T3 — Tùy chọn** | Ngữ pháp yếu (liên quan) | Mẫu ngữ pháp match từ `grammar_bank` trong câu sai | Gợi ý ôn ngữ pháp; WF ít phụ thuộc trực tiếp |

**Khuyến nghị cho đồ án:** triển khai **T1 đầy đủ** + **T2 đơn giản** (trích từ token/kanji trong câu sai). **T3** chỉ làm nếu còn bandwidth — match chuỗi con với `grammar` trong kho Stream 3.

### 3.2 Đề xuất câu hỏi dựa trên tiêu chí nào?

**Tiêu chí chính (bắt buộc):**

1. **Nhãn WF yếu** — phân bổ số câu theo trọng số điểm yếu (xem mục 5).
2. **Cấp độ JLPT** — chỉ dùng câu/từ trong phạm vi `target_level` (và có thể level-1 nếu muốn dễ hơn).
3. **Độ khó trong nhãn** — ưu tiên câu có distractor “gần nghĩa” nếu người học đã vượt mức cơ bản.

**Tiêu chí phụ (mở rộng):**

4. **Tránh lặp** — không đưa lại câu đã làm đúng gần đây (spaced repetition đơn giản).
5. **Từ vựng lỗ hổng** — ưu tiên câu chứa từ trong `learner_vocab_gaps` (T2).
6. **Ngữ pháp lỗ hổng** — ưu tiên câu match `learner_grammar_gaps` (T3).

**Công thức phân bổ số câu (ví dụ bộ 20 câu):**

```
weakness_score(label) = error_rate(label) × recency_factor(label)
recency_factor = 1.0 nếu sai trong 7 ngày qua, else 0.7

quota(label) = round(20 × weakness_score(label) / sum(weakness_score))
```

Đảm bảo mỗi nhãn có **ít nhất 1 câu** nếu từng có sai > 0.

**Nguồn câu đề xuất:**

- **Ưu tiên 1:** Lấy từ `question_bank` (đã scrape) thỏa nhãn + level.
- **Ưu tiên 2:** Sinh mới qua Generation module + post-check classifier (F09).

---

## 4. Kiến trúc hệ thống đề xuất

```mermaid
flowchart TB
  subgraph client [WebClient]
    UI[React_or_NextJS]
  end

  subgraph api [BackendAPI]
    Auth[AuthService]
    DiagSvc[DiagnosticService]
    ProfileSvc[LearnerProfileService]
    RecSvc[RecommendationService]
    QBank[QuestionBankService]
    MLGateway[MLGateway]
  end

  subgraph ml [MLServices]
    Clf3[BERT_3class]
    Clf2[BERT_2class_WF]
    Gen[QuestionGenerator]
  end

  subgraph db [PostgreSQL]
    Tables[(Tables)]
  end

  UI --> Auth
  UI --> DiagSvc
  UI --> ProfileSvc
  UI --> RecSvc
  DiagSvc --> QBank
  RecSvc --> ProfileSvc
  RecSvc --> QBank
  RecSvc --> MLGateway
  MLGateway --> Clf3
  MLGateway --> Clf2
  MLGateway --> Gen
  Auth --> Tables
  DiagSvc --> Tables
  ProfileSvc --> Tables
  RecSvc --> Tables
  QBank --> Tables
```

**Stack gợi ý (có thể điều chỉnh theo team):**

| Thành phần | Công nghệ | Lý do |
|------------|-----------|--------|
| Frontend | **Next.js** hoặc **React + Vite** | UI nhanh, SSR tùy chọn |
| Backend | **FastAPI** (Python) | Tái sử dụng ecosystem ML hiện có |
| DB | **PostgreSQL** (dev: SQLite OK) | Quan hệ rõ, báo cáo SQL dễ |
| ORM | SQLAlchemy 2 + Alembic | Migration schema |
| Auth | JWT + httpOnly cookie | Đơn giản cho đồ án |
| ML serving | FastAPI route load `transformers` hoặc ONNX | Gọi BERT đã fine-tune |

---

## 5. Logic phân tích hồ sơ người học (chi tiết)

### 5.1 Sự kiện cần ghi nhận

Mỗi lần người học trả lời một câu, lưu một **attempt**:

| Trường | Kiểu | Ý nghĩa |
|--------|------|---------|
| `user_id` | UUID | Người học |
| `session_id` | UUID | Thuộc phiên chẩn đoán hoặc luyện tập |
| `question_id` | UUID | Câu trong ngân hàng (hoặc generated) |
| `selected_index` | int 0–3 | Đáp án chọn |
| `is_correct` | bool | So với `correct_answer` |
| `label` | enum | `prefix` / `suffix` / `compound_verb` (ground truth từ ngân hàng) |
| `response_time_ms` | int | Tùy chọn — phát hiện đoán mò |
| `answered_at` | timestamp | Thời điểm |

### 5.2 Chỉ số tổng hợp theo nhãn (T1)

Cập nhật sau mỗi phiên (hoặc real-time):

```
attempts_label = số lần làm câu có label L
correct_label  = số lần đúng
error_rate_label = 1 - (correct_label / attempts_label)   nếu attempts_label > 0
```

**Điểm yếu hiển thị trên dashboard:**

- Biểu đồ cột 3 nhãn: `error_rate` (%)
- Nhãn “cần ưu tiên” = `argmax(error_rate)` với `attempts_label >= 3`

### 5.3 Trích xuất từ vựng yếu (T2) — phiên bản đơn giản

Sau mỗi câu **sai**:

1. Tokenize câu hỏi (MeCab / Sudachi) hoặc regex kanji.
2. Loại stopword, loại morpheme đáp án (prefix/suffix piece).
3. Tra `vocab_bank` theo `target_level` → nếu từ có trong kho và chưa từng trả lời đúng câu chứa từ đó → thêm vào `learner_vocab_gaps`.
4. Tăng `gap_score` mỗi lần sai liên quan.

**Không** dùng T2 làm tiêu chí phân bổ chính; chỉ hiển thị panel “Từ nên ôn thêm”.

### 5.4 Trích xuất ngữ pháp yếu (T3) — tùy chọn

- Với mỗi câu sai, tìm substring match với `grammar.pattern` trong `grammar_bank` (level ≤ target).
- Ghi `grammar_id` + `miss_count`.

### 5.5 Cập nhật hồ sơ sau phiên luyện tập

```text
1. Ghi attempts vào DB
2. Recompute label_stats (T1)
3. Cập nhật vocab_gaps (T2) nếu bật
4. Cập nhật grammar_gaps (T3) nếu bật
5. Gọi RecommendationService → tạo practice_plan mới
```

---

## 6. Thiết kế cơ sở dữ liệu

### 6.1 Sơ đồ quan hệ (tóm tắt)

```mermaid
erDiagram
  users ||--o| learner_profiles : has
  users ||--o{ study_sessions : takes
  study_sessions ||--o{ question_attempts : contains
  question_bank ||--o{ question_attempts : referenced_by
  users ||--o{ learner_label_stats : aggregated
  users ||--o{ learner_vocab_gaps : optional
  users ||--o{ practice_plans : receives
  practice_plans ||--o{ practice_plan_items : contains
  question_bank }o--|| wf_labels : has
  vocab_bank }o--|| jlpt_levels : scoped
  grammar_bank }o--|| jlpt_levels : scoped
```

### 6.2 Bảng chi tiết

#### `users`

| Cột | Kiểu | Ghi chú |
|-----|------|---------|
| id | UUID PK | |
| email | VARCHAR UNIQUE | |
| password_hash | VARCHAR | bcrypt |
| display_name | VARCHAR | |
| created_at | TIMESTAMPTZ | |

#### `learner_profiles`

| Cột | Kiểu | Ghi chú |
|-----|------|---------|
| user_id | UUID PK/FK | 1-1 với users |
| target_level | ENUM N5..N1 | Cấp đang ôn |
| exam_date | DATE NULL | |
| onboarding_done | BOOLEAN | Đã xong chẩn đoán? |
| updated_at | TIMESTAMPTZ | |

#### `jlpt_levels` (lookup)

| level_code | sort_order |
|------------|------------|
| N5..N1 | 1..5 |

#### `wf_labels` (lookup)

| code | name_vi |
|------|---------|
| prefix | Tiền tố |
| suffix | Hậu tố |
| compound_verb | Động từ ghép |

#### `question_bank`

| Cột | Kiểu | Ghi chú |
|-----|------|---------|
| id | UUID PK | |
| question_text | TEXT | Có `（　）` |
| choice_0..3 | VARCHAR | |
| correct_index | SMALLINT | 0–3 |
| label | FK wf_labels | |
| level | FK jlpt_levels | Ước lượng N2/N3… |
| source | VARCHAR | nihonez, biglobe, … |
| source_id | VARCHAR NULL | id gốc nếu có |
| is_active | BOOLEAN | |
| created_at | TIMESTAMPTZ | |

#### `vocab_bank` (import Stream 2)

| Cột | Kiểu |
|-----|------|
| id | SERIAL PK |
| word | VARCHAR |
| reading | VARCHAR |
| meaning | TEXT |
| level | FK jlpt_levels |

#### `grammar_bank` (import Stream 3)

| Cột | Kiểu |
|-----|------|
| id | SERIAL PK |
| grammar | VARCHAR |
| meaning | TEXT |
| structure | TEXT |
| level | FK jlpt_levels |

#### `study_sessions`

| Cột | Kiểu | Ghi chú |
|-----|------|---------|
| id | UUID PK | |
| user_id | UUID FK | |
| session_type | ENUM | `diagnostic`, `practice`, `review` |
| started_at | TIMESTAMPTZ | |
| finished_at | TIMESTAMPTZ NULL | |
| meta | JSONB | Số câu, điểm, v.v. |

#### `question_attempts`

| Cột | Kiểu |
|-----|------|
| id | UUID PK |
| session_id | UUID FK |
| user_id | UUID FK |
| question_id | UUID FK |
| selected_index | SMALLINT |
| is_correct | BOOLEAN |
| label | VARCHAR | Denormalize để query nhanh |
| response_time_ms | INT NULL |
| answered_at | TIMESTAMPTZ |

**Index:** `(user_id, label, answered_at)`, `(session_id)`.

#### `learner_label_stats` (snapshot / cache)

| Cột | Kiểu |
|-----|------|
| user_id | UUID |
| label | VARCHAR |
| attempt_count | INT |
| correct_count | INT |
| error_rate | FLOAT |
| last_attempt_at | TIMESTAMPTZ |
| PK | (user_id, label) |

Có thể **tính on-the-fly** từ `question_attempts` thay vì bảng riêng; bảng cache giúp dashboard nhanh.

#### `learner_vocab_gaps` (T2, tùy chọn)

| Cột | Kiểu |
|-----|------|
| user_id | UUID |
| vocab_id | INT FK |
| gap_score | FLOAT |
| last_seen_at | TIMESTAMPTZ |
| PK | (user_id, vocab_id) |

#### `learner_grammar_gaps` (T3, tùy chọn)

| Cột | Kiểu |
|-----|------|
| user_id | UUID |
| grammar_id | INT FK |
| miss_count | INT |
| PK | (user_id, grammar_id) |

#### `practice_plans`

| Cột | Kiểu |
|-----|------|
| id | UUID PK |
| user_id | UUID FK |
| created_at | TIMESTAMPTZ |
| reason | VARCHAR | `post_diagnostic`, `post_practice` |
| target_count | INT |
| label_quota | JSONB | `{"prefix":4,"suffix":10,"compound_verb":6}` |

#### `practice_plan_items`

| Cột | Kiểu |
|-----|------|
| plan_id | UUID FK |
| sort_order | INT |
| question_id | UUID FK NULL |
| generated_question_id | UUID FK NULL |
| label | VARCHAR |

#### `generated_questions` (F09)

| Cột | Kiểu |
|-----|------|
| id | UUID PK |
| question_text | TEXT |
| choices | JSONB |
| correct_index | SMALLINT |
| label | VARCHAR |
| level | VARCHAR |
| validation_status | ENUM | `pending`, `approved`, `rejected` |
| created_at | TIMESTAMPTZ |

#### `diagnostic_blueprints`

Định nghĩa bộ chẩn đoán cố định (để mọi sinh viên comparable):

| Cột | Kiểu |
|-----|------|
| id | SERIAL PK |
| level | VARCHAR |
| question_id | UUID FK |
| sort_order | INT |

---

## 7. API Backend (REST) — danh sách endpoint

| Method | Path | Mô tả |
|--------|------|--------|
| POST | `/auth/register` | Đăng ký |
| POST | `/auth/login` | Đăng nhập → JWT |
| GET | `/me/profile` | Hồ sơ + stats tóm tắt |
| PATCH | `/me/profile` | Cập nhật target_level |
| POST | `/diagnostic/start` | Tạo session chẩn đoán |
| GET | `/diagnostic/{sessionId}/questions` | Lấy danh sách câu |
| POST | `/diagnostic/{sessionId}/submit` | Nộp đáp án (1 câu hoặc cả phiên) |
| GET | `/me/weakness` | T1 (+ T2/T3 nếu có) |
| POST | `/practice/plan` | Tạo đề xuất bài ôn |
| GET | `/practice/plan/{planId}` | Chi tiết kế hoạch |
| POST | `/practice/{planId}/submit` | Nộp kết quả luyện tập |
| GET | `/me/history` | Lịch sử phiên |
| POST | `/admin/questions/import` | Import JSON scrape |
| POST | `/ml/classify` | (nội bộ) Gọi BERT 3 lớp |
| POST | `/ml/generate` | (nội bộ) Sinh câu |

---

## 8. Giao diện web — màn hình & luồng

### 8.1 Sơ đồ trang

| Trang | Route gợi ý | Chức năng |
|-------|-------------|-----------|
| Trang chủ | `/` | Giới thiệu, CTA đăng nhập |
| Đăng ký / Đăng nhập | `/auth/*` | F01 |
| Onboarding | `/onboarding` | Chọn level JLPT (F02) |
| Chẩn đoán | `/diagnostic` | Làm bài test (F03–F04) |
| Kết quả chẩn đoán | `/diagnostic/result` | Biểu đồ điểm yếu (F05) |
| Dashboard | `/dashboard` | Tổng quan + nút “Luyện tập” (F05–F06) |
| Luyện tập | `/practice/{planId}` | MCQ từng câu (F07) |
| Kết quả luyện | `/practice/result` | Điểm + gợi ý tiếp |
| Từ vựng gợi ý | `/vocab-gaps` | Panel T2 (F11) |
| Lịch sử | `/history` | F10 |
| Admin | `/admin` | F13 (role admin) |

### 8.2 Wireframe logic (Dashboard)

```
┌─────────────────────────────────────────────────────────┐
│  Xin chào, [Tên] — Mục tiêu: JLPT N3                   │
├─────────────────────────────────────────────────────────┤
│  Điểm yếu WF (sau 24 câu chẩn đoán)                     │
│  [████░░] prefix     25% sai                            │
│  [████████] suffix   80% sai  ← Ưu tiên                  │
│  [███░░░] compound   40% sai                            │
├─────────────────────────────────────────────────────────┤
│  Đề xuất: 20 câu — 10 suffix, 5 compound, 5 prefix     │
│  [ Bắt đầu luyện tập ]                                  │
├─────────────────────────────────────────────────────────┤
│  Từ nên ôn thêm (T2): 政治, 料, 風 ...                  │
└─────────────────────────────────────────────────────────┘
```

### 8.3 UX lưu ý

- Hiển thị tiến độ câu (3/20).
- Sau mỗi câu: phản hồi đúng/sai + giải thích ngắn (đáp án đúng).
- Không bắt buộc furigana toàn trang — tùy level (N3 có thể bật toggle furigana).

---

## 9. Tích hợp mô hình AI hiện có

| Mô hình | Dùng ở đâu trong app |
|---------|---------------------|
| BERT 3 lớp (`prefix/suffix/compound_verb`) | Xác nhận nhãn câu import; hậu kiểm câu sinh; (tùy chọn) phân tích câu ngoài ngân hàng |
| BERT 2 lớp (WF vs không-WF) | Lọc câu lạ khi import hoặc khi user paste câu tự tạo |
| Generation (chưa code) | `POST /ml/generate` → lưu `generated_questions` → duyệt tự động + rule |

**MLGateway** nên tách service để notebook Colab không phải chạy trong request path production — export model về `models/` trong repo.

---

## 10. Lộ trình triển khai (đề xuất)

### Phase 1 — Nền tảng (2–3 tuần)

- [ ] Schema DB + migration
- [ ] Script import `question_bank` từ JSON scrape
- [ ] Auth + profile API
- [ ] Diagnostic flow (F03–F05) chỉ dùng T1
- [ ] UI: onboarding, diagnostic, dashboard cơ bản

### Phase 2 — Cá nhân hóa (1–2 tuần)

- [ ] RecommendationService (quota theo nhãn)
- [ ] Practice flow (F06–F07)
- [ ] Cập nhật `learner_label_stats` sau mỗi phiên
- [ ] Lịch sử phiên (F10 lite)

### Phase 3 — Mở rộng & đồ án (1–2 tuần)

- [ ] T2 vocab gaps + màn hình gợi ý từ
- [ ] Tích hợp Generation + post-check
- [ ] Export báo cáo PDF (F14)
- [ ] Viết Chương 6–7 báo cáo khớp demo

---

## 11. Rủi ro & giảm thiểu

| Rủi ro | Giảm thiểu |
|--------|------------|
| Ngân hàng câu ít (~223) | Xoay vòng + sinh câu; tránh user làm trùng bằng `attempt` history |
| Nhãn scrape không chuẩn | Rule + BERT 3 lớp khi import; review thủ công mẫu |
| T2/T3 tốn công | Chỉ làm T2 đơn giản; T3 để future work trong báo cáo |
| Model Colab tách rời | Export ONNX/torch + Dockerfile API |

---

## 12. Mapping sang báo cáo đồ án

| Chương báo cáo | Nội dung lấy từ PLAN |
|----------------|----------------------|
| Chương 3 | Mục 4 (kiến trúc), 8 (UI) |
| Chương 6 | Mục 9 (Generation), `practice_plans` |
| Chương 7 | Mục 5 (logic hồ sơ), 10 (triển khai), demo |

---

## 13. Quyết định thiết kế đã chốt (tóm tắt)

1. **Đề xuất bài tập chủ yếu theo nhãn WF (T1)** — đúng mục tiêu đề tài.  
2. **Từ vựng (T2)** = gợi ý phụ, trích từ câu sai, không thay thế phân bổ nhãn.  
3. **Ngữ pháp (T3)** = tùy chọn / future work.  
4. **DB quan hệ** lưu attempts chi tiết; stats có thể cache.  
5. **Web** = SPA + FastAPI + PostgreSQL; ML qua gateway nội bộ.

---

*Tài liệu này là bản thiết kế làm việc; cập nhật khi triển khai thay đổi scope hoặc stack.*
