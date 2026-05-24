# CODE_WEB.md — Đặc tả triển khai hệ thống JLPT Word Formation

**Đề tài:** Hệ thống sinh câu hỏi cá nhân hóa hỗ trợ ôn tập JLPT — dạng Cấu tạo từ (語形成)  
**Mục đích tài liệu:** Hướng dẫn đầy đủ để triển khai phần web của hệ thống, bao gồm backend, frontend, database và tích hợp mô hình AI đã có sẵn.

---

## 1. Tổng quan hệ thống

### 1.1 Bài toán
Sinh viên ôn JLPT thường yếu ở dạng bài **Cấu tạo từ** (tiền tố / hậu tố / động từ ghép) nhưng không biết mình yếu nhóm nào và không có công cụ tập trung đúng điểm yếu.

### 1.2 Giải pháp
Ứng dụng web thực hiện 3 bước:
1. **Chẩn đoán** — Cho người học làm bài kiểm tra đầu vào, tự động xác định tỷ lệ sai theo từng nhóm (prefix / suffix / compound_verb).
2. **Phân tích** — Tính điểm yếu có trọng số dựa trên error_rate và recency.
3. **Luyện tập cá nhân hóa** — Đề xuất bộ bài tập phân bổ theo điểm yếu; nếu ngân hàng câu không đủ thì gọi Generation model sinh câu mới, dùng Classification model kiểm tra nhãn trước khi đưa vào bài.

### 1.3 Hai mô hình AI đã có (không cần train lại)
| Mô hình | Chức năng | Dùng ở đâu trong app |
|---------|-----------|----------------------|
| BERT 3-class | Phân loại câu WF thành prefix / suffix / compound_verb | Import câu vào DB; hậu kiểm câu sinh mới |

model được **load một lần khi khởi động** MLGateway service, không load theo từng request.

---

## 2. Tech Stack

| Thành phần | Công nghệ | Ghi chú |
|------------|-----------|---------|
| Frontend | **React + Vite** (TypeScript) | SPA, không cần SSR |
| Backend | **FastAPI** (Python 3.11+) | Reuse ecosystem ML hiện có |
| Database | **PostgreSQL 15+** (dev: SQLite OK) | |
| ORM | **SQLAlchemy 2** + **Alembic** | Migration schema |
| Auth | **JWT** (access token) + httpOnly cookie | `python-jose` + `passlib[bcrypt]` |
| ML Serving | FastAPI route riêng, load `transformers` hoặc ONNX | Load model lúc startup |
| HTTP Client | **Axios** (frontend) | |
| Charts | **Recharts** | Biểu đồ điểm yếu dashboard |
| Styling | **Tailwind CSS** | |

---

## 3. Cấu trúc thư mục

```
project/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── database.py             # SQLAlchemy engine + session
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── user.py
│   │   │   ├── question.py
│   │   │   ├── session.py
│   │   │   └── learner.py
│   │   ├── schemas/                # Pydantic schemas (request/response)
│   │   ├── routers/                # FastAPI routers theo domain
│   │   │   ├── auth.py
│   │   │   ├── diagnostic.py
│   │   │   ├── practice.py
│   │   │   ├── profile.py
│   │   │   └── ml.py
│   │   ├── services/               # Business logic
│   │   │   ├── recommendation.py   # Tính weakness_score, tạo practice_plan
│   │   │   ├── profile.py          # Cập nhật learner_label_stats
│   │   │   └── ml_gateway.py       # Gọi BERT models
│   │   └── core/
│   │       ├── config.py           # Settings (env vars)
│   │       └── security.py         # JWT utils, password hash
│   ├── alembic/                    # DB migrations
│   ├── models_ai/                  # Thư mục chứa file model đã train (.pt / .onnx)
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Home.tsx
│   │   │   ├── Auth.tsx
│   │   │   ├── Onboarding.tsx
│   │   │   ├── Diagnostic.tsx
│   │   │   ├── DiagnosticResult.tsx
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Practice.tsx
│   │   │   ├── PracticeResult.tsx
│   │   │   └── History.tsx
│   │   ├── components/
│   │   │   ├── WeaknessChart.tsx   # Biểu đồ 3 cột error_rate
│   │   │   ├── QuestionCard.tsx    # MCQ 4 lựa chọn
│   │   │   ├── ProgressBar.tsx     # Tiến độ câu (3/20)
│   │   │   └── VocabGapPanel.tsx   # Từ nên ôn thêm (T2)
│   │   ├── api/                    # Axios API calls
│   │   ├── store/                  # React Context hoặc Zustand
│   │   └── types/                  # TypeScript interfaces
│   └── vite.config.ts
│
└── docker-compose.yml              # PostgreSQL + backend + frontend
```

---

## 4. Database Schema

### 4.1 Sơ đồ quan hệ

```
users ──────────────── learner_profiles (1-1)
  │
  ├──── study_sessions ──── question_attempts
  │
  ├──── learner_label_stats (1 row per label per user)
  │
  ├──── learner_vocab_gaps (optional, T2)
  │
  └──── practice_plans ──── practice_plan_items
                                  │
                          question_bank ──── wf_labels
                          generated_questions
```

### 4.2 Chi tiết từng bảng

#### `users`
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid()
email           VARCHAR(255) UNIQUE NOT NULL
password_hash   VARCHAR(255) NOT NULL           -- bcrypt
display_name    VARCHAR(100) NOT NULL
role            VARCHAR(20) DEFAULT 'learner'   -- 'learner' | 'admin'
created_at      TIMESTAMPTZ DEFAULT now()
```

#### `learner_profiles`
```sql
user_id         UUID PRIMARY KEY REFERENCES users(id)
target_level    VARCHAR(2) NOT NULL              -- 'N1' | 'N2' | 'N3' | 'N4' | 'N5'
exam_date       DATE NULL
onboarding_done BOOLEAN DEFAULT FALSE            -- TRUE sau khi xong bài chẩn đoán đầu tiên
updated_at      TIMESTAMPTZ DEFAULT now()
```

#### `question_bank`
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid()
question_text   TEXT NOT NULL                   -- Có （　） là chỗ điền
choice_0        VARCHAR(100) NOT NULL
choice_1        VARCHAR(100) NOT NULL
choice_2        VARCHAR(100) NOT NULL
choice_3        VARCHAR(100) NOT NULL
correct_index   SMALLINT NOT NULL               -- 0–3
label           VARCHAR(20) NOT NULL            -- 'prefix' | 'suffix' | 'compound_verb'
level           VARCHAR(2) NOT NULL             -- 'N1'–'N5'
difficulty_score FLOAT DEFAULT 0.5             -- 0.0 (dễ) → 1.0 (khó); tính từ distractor quality
source          VARCHAR(100)                    -- 'nihonez' | 'biglobe' | ...
source_id       VARCHAR(100) NULL
is_active       BOOLEAN DEFAULT TRUE
created_at      TIMESTAMPTZ DEFAULT now()
```

#### `generated_questions`
```sql
id                  UUID PRIMARY KEY DEFAULT gen_random_uuid()
question_text       TEXT NOT NULL
choices             JSONB NOT NULL              -- ["選択肢A", "B", "C", "D"]
correct_index       SMALLINT NOT NULL
label               VARCHAR(20) NOT NULL
level               VARCHAR(2) NOT NULL
difficulty_score    FLOAT DEFAULT 0.5
triggered_by_plan_id UUID REFERENCES practice_plans(id) NULL
target_label        VARCHAR(20) NULL            -- nhãn yếu mà generation hướng đến
target_level        VARCHAR(2) NULL
validation_status   VARCHAR(20) DEFAULT 'pending'  -- 'pending' | 'approved' | 'rejected'
created_at          TIMESTAMPTZ DEFAULT now()
```

#### `study_sessions`
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid()
user_id         UUID REFERENCES users(id) NOT NULL
session_type    VARCHAR(20) NOT NULL            -- 'diagnostic' | 'practice'
started_at      TIMESTAMPTZ DEFAULT now()
finished_at     TIMESTAMPTZ NULL
total_questions INT DEFAULT 0
correct_count   INT DEFAULT 0
```

#### `question_attempts`
```sql
id                UUID PRIMARY KEY DEFAULT gen_random_uuid()
session_id        UUID REFERENCES study_sessions(id) NOT NULL
user_id           UUID REFERENCES users(id) NOT NULL
question_id       UUID NULL                    -- FK tới question_bank
generated_qid     UUID NULL                    -- FK tới generated_questions
selected_index    SMALLINT NOT NULL
is_correct        BOOLEAN NOT NULL
label             VARCHAR(20) NOT NULL         -- denormalize để query nhanh
response_time_ms  INT NULL
answered_at       TIMESTAMPTZ DEFAULT now()

-- Index: (user_id, label, answered_at), (session_id)
```

#### `learner_label_stats`
```sql
user_id         UUID REFERENCES users(id)
label           VARCHAR(20)                    -- 'prefix' | 'suffix' | 'compound_verb'
attempt_count   INT DEFAULT 0
correct_count   INT DEFAULT 0
error_rate      FLOAT DEFAULT 0.0              -- 1 - (correct_count / attempt_count)
last_attempt_at TIMESTAMPTZ NULL
PRIMARY KEY (user_id, label)
```

#### `practice_plans`
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid()
user_id         UUID REFERENCES users(id) NOT NULL
created_at      TIMESTAMPTZ DEFAULT now()
reason          VARCHAR(30) NOT NULL           -- 'post_diagnostic' | 'post_practice'
target_count    INT DEFAULT 20
label_quota     JSONB NOT NULL                 -- {"prefix": 4, "suffix": 10, "compound_verb": 6}
is_completed    BOOLEAN DEFAULT FALSE
```

#### `practice_plan_items`
```sql
plan_id         UUID REFERENCES practice_plans(id) NOT NULL
sort_order      INT NOT NULL
question_id     UUID NULL                      -- từ question_bank
generated_qid   UUID NULL                      -- từ generated_questions
label           VARCHAR(20) NOT NULL
question_source VARCHAR(20) NOT NULL           -- 'bank' | 'generated'
PRIMARY KEY (plan_id, sort_order)
```

#### `diagnostic_blueprints`
```sql
id              SERIAL PRIMARY KEY
level           VARCHAR(2) NOT NULL
question_id     UUID REFERENCES question_bank(id) NOT NULL
sort_order      INT NOT NULL
-- Mỗi level có 21 câu cố định: 7 prefix + 7 suffix + 7 compound_verb
```

#### `vocab_bank` (T2 - optional)
```sql
id              SERIAL PRIMARY KEY
word            VARCHAR(100) NOT NULL
reading         VARCHAR(100)
meaning         TEXT
level           VARCHAR(2) NOT NULL
```

#### `learner_vocab_gaps` (T2 - optional)
```sql
user_id         UUID REFERENCES users(id)
vocab_id        INT REFERENCES vocab_bank(id)
gap_score       FLOAT DEFAULT 1.0
last_seen_at    TIMESTAMPTZ DEFAULT now()
PRIMARY KEY (user_id, vocab_id)
```

---

## 5. API Endpoints

### Auth
```
POST   /auth/register          -- Đăng ký {email, password, display_name}
POST   /auth/login             -- Đăng nhập → trả JWT trong httpOnly cookie
POST   /auth/logout            -- Xóa cookie
GET    /auth/me                -- Thông tin user hiện tại
```

### Profile
```
GET    /me/profile             -- Hồ sơ + learner_label_stats tóm tắt
PATCH  /me/profile             -- Cập nhật target_level, exam_date
GET    /me/weakness            -- T1: error_rate 3 nhãn; T2: vocab_gaps (nếu có)
GET    /me/history             -- Danh sách study_sessions đã hoàn thành
```

### Diagnostic
```
POST   /diagnostic/start       -- Tạo study_session type=diagnostic, trả danh sách câu từ blueprint
POST   /diagnostic/{sessionId}/answer   -- Nộp đáp án 1 câu, trả {is_correct, correct_index, explanation}
POST   /diagnostic/{sessionId}/finish   -- Kết thúc phiên, trigger tạo practice_plan đầu tiên
GET    /diagnostic/{sessionId}/result   -- Kết quả chẩn đoán (error_rate 3 nhãn, plan_id mới)
```

### Practice
```
POST   /practice/plan          -- Tạo practice_plan mới dựa trên learner_label_stats hiện tại
GET    /practice/plans         -- Danh sách practice_plans của user
GET    /practice/plan/{planId} -- Chi tiết plan + danh sách câu
POST   /practice/{planId}/answer    -- Nộp đáp án 1 câu
POST   /practice/{planId}/finish    -- Kết thúc phiên luyện tập, cập nhật stats, tạo plan mới
GET    /practice/{planId}/result    -- Kết quả phiên
```

### ML (internal — không expose ra public)
```
POST   /ml/classify            -- Gọi BERT 3-class, trả {label, confidence}
POST   /ml/generate            -- Sinh câu mới {target_label, target_level} → lưu generated_questions
```

### Admin
```
POST   /admin/questions/import -- Import JSON scrape vào question_bank (chạy BERT verify nhãn)
GET    /admin/questions        -- Danh sách câu, filter theo label/level/is_active
PATCH  /admin/questions/{id}   -- Sửa câu, đổi is_active
GET    /admin/stats            -- Thống kê hệ thống
```

---

## 6. Luồng sử dụng ứng dụng (User Flow)

### Giai đoạn 1 — Onboarding (1 lần)
```
/auth/register → /onboarding (chọn level JLPT) → /diagnostic (tự động chuyển)
```

### Giai đoạn 2 — Chẩn đoán (1 lần, ~10 phút)
```
POST /diagnostic/start
  → Lấy 21 câu từ diagnostic_blueprints (7 prefix + 7 suffix + 7 compound_verb) theo target_level
  → Hiển thị từng câu MCQ 4 lựa chọn, có progress bar (câu 1/21)
  → Sau mỗi câu: POST /diagnostic/{id}/answer → hiển thị đúng/sai + giải thích
POST /diagnostic/{id}/finish
  → Tính error_rate 3 nhãn → ghi learner_label_stats
  → Tạo practice_plan đầu tiên (reason='post_diagnostic')
  → Redirect sang /diagnostic/result
```

**Màn hình kết quả chẩn đoán:**
- Biểu đồ cột 3 nhãn (error_rate %)
- Nhóm yếu nhất được highlight
- Nút "Bắt đầu luyện tập" → /practice/{planId}

### Giai đoạn 3 — Vòng lặp luyện tập (lặp mỗi lần ôn)
```
/dashboard
  → Hiển thị biểu đồ điểm yếu cập nhật
  → Hiển thị plan hiện tại: "20 câu — 10 suffix, 5 compound, 5 prefix"
  → Nút "Bắt đầu"

/practice/{planId}
  → GET /practice/plan/{planId} để lấy danh sách câu
  → Hiển thị MCQ từng câu, có progress bar
  → POST /practice/{planId}/answer sau mỗi câu
  → POST /practice/{planId}/finish khi xong

  [Nền: finish gọi]
    1. Ghi question_attempts
    2. Recompute learner_label_stats
    3. Update vocab_gaps (T2, nếu bật)
    4. Tạo practice_plan mới (reason='post_practice')

/practice/{planId}/result
  → Điểm phiên này vs phiên trước
  → Nhóm nào cải thiện / còn yếu
  → Panel "Từ nên ôn thêm" (T2, nếu có data)
  → Nút "Luyện tập tiếp" → /dashboard
```

### Logic chọn câu cho practice_plan
```python
# Tính weakness_score cho mỗi nhãn
weakness_score(label) = error_rate(label) * recency_factor(label)
recency_factor = 1.0 nếu last_attempt_at trong 7 ngày qua, else 0.7

# Phân bổ quota (tổng 20 câu)
quota(label) = round(20 * weakness_score(label) / sum(all weakness_scores))
# Đảm bảo mỗi nhãn có ít nhất 1 câu nếu từng sai > 0

# Chọn câu theo thứ tự ưu tiên:
# 1. Từ question_bank: filter label + level + is_active=True
#    Ưu tiên câu chưa làm hoặc làm sai gần đây
#    Sắp xếp theo difficulty_score tăng dần nếu error_rate > 0.6 (chưa vững)
# 2. Nếu question_bank không đủ quota:
#    Gọi POST /ml/generate với {target_label, target_level}
#    Gọi POST /ml/classify để verify nhãn (confidence >= 0.8 mới dùng)
#    Lưu vào generated_questions với triggered_by_plan_id
```

---

## 7. Tính năng chi tiết

### MVP (bắt buộc)
| ID | Tính năng | Mô tả |
|----|-----------|-------|
| F01 | Đăng ký / Đăng nhập | Email + password, JWT httpOnly cookie |
| F02 | Onboarding | Chọn level N1–N5, ngày thi (optional) |
| F03 | Bài chẩn đoán | 21 câu stratified theo blueprint, cố định per level |
| F04 | Làm bài MCQ | 4 lựa chọn, feedback sau mỗi câu, progress bar |
| F05 | Dashboard điểm yếu | Biểu đồ 3 cột Recharts, highlight nhóm ưu tiên |
| F06 | Đề xuất bài ôn | Tính quota từ weakness_score, tạo practice_plan |
| F07 | Phiên luyện tập | Làm bài plan, cập nhật stats sau phiên |
| F08 | Import câu hỏi | Upload JSON → BERT verify nhãn → lưu question_bank |

### Mở rộng (nếu còn thời gian)
| ID | Tính năng | Mô tả |
|----|-----------|-------|
| F09 | Sinh câu mới | Generation model + BERT post-check, lưu generated_questions |
| F10 | Lịch sử tiến bộ | Error rate theo phiên, biểu đồ đường |
| F11 | Gợi ý từ vựng | Panel T2: từ trong câu sai chưa thuộc |
| F13 | Admin panel | CRUD câu hỏi, toggle is_active, xem stats |

---

## 8. Tích hợp mô hình AI

### 8.1 Cách load model
```python
# backend/app/services/ml_gateway.py
# Load 1 lần khi khởi động, giữ trong module-level variable

_clf3 = None  # BERT 3-class
_clf2 = None  # BERT 2-class

def get_clf3():
    global _clf3
    if _clf3 is None:
        _clf3 = pipeline("text-classification", model="models_ai/bert_3class")
    return _clf3
```

### 8.2 Giao diện gọi model
```python
# Phân loại câu bằng BERT 3-class
POST /ml/classify
Content-Type: application/json

{
  "question_text": "昨日は雨が降ったので、家にいました。"
}

# Response
{
  "label": "suffix",
  "confidence": 0.94
}
# Sinh câu mới theo nhãn và level
POST /ml/generate
Content-Type: application/json

{
  "target_label": "suffix",
  "target_level": "N3"
}

# Response
{
  "question_text": "先生に本を貸してもらった。",
  "choices": [
    "かして",
    "かされて",
    "かしてもらって",
    "かしていただいて"
  ],
  "correct_index": 2,
  "predicted_label": "suffix",
  "confidence": 0.91
}
```

### 8.3 Quy trình import câu từ JSON scrape
```
1. Upload file JSON qua POST /admin/questions/import
2. Với mỗi câu:
   a. Gọi is_wf_question() → bỏ qua nếu False
   b. Gọi classify_wf_label() → ghi nhận label + confidence
   c. Nếu confidence < 0.7 → đánh dấu cần review thủ công (is_active=False)
   d. Lưu vào question_bank
3. Trả về báo cáo: bao nhiêu câu imported / skipped / flagged
```

---

## 9. Quy tắc lập trình

### Backend (FastAPI / Python)
- Mỗi router chỉ xử lý HTTP, logic nghiệp vụ để trong `services/`
- Dùng Pydantic schemas cho tất cả request/response — không trả raw ORM object
- Validate đầu vào tại boundary (router); tin tưởng service layer không cần validate lại
- Dùng SQLAlchemy `select()` style mới (không dùng `Query` style cũ)
- Mỗi request DB dùng dependency injection session: `db: Session = Depends(get_db)`
- Lỗi trả về chuẩn: `{"detail": "message"}` với HTTP status code phù hợp
- Không hardcode level, label — dùng Enum Python:
  ```python
  class WFLabel(str, Enum):
      prefix = "prefix"
      suffix = "suffix"
      compound_verb = "compound_verb"
  ```

### Frontend (React / TypeScript)
- Mỗi page là một component độc lập trong `pages/`
- API calls tập trung trong `api/` — không gọi axios trực tiếp trong component
- State người dùng (user info, current plan) dùng React Context
- Không dùng `any` trong TypeScript — define interface cho tất cả API response
- Form validation: chỉ validate những gì thực sự cần (email format, password không rỗng)

### Database
- Tất cả migration qua Alembic — không chạy DDL thủ công trên production DB
- UUID cho tất cả bảng chính (users, questions, sessions, plans)
- SERIAL cho lookup tables (vocab_bank, grammar_bank, diagnostic_blueprints)
- Denormalize `label` vào `question_attempts` để query không cần JOIN

### Security
- Hash password bằng bcrypt (cost factor 12)
- JWT expire sau 8 giờ, lưu trong httpOnly cookie (không localStorage)
- ML endpoints (`/ml/*`) chỉ gọi được từ internal — thêm middleware kiểm tra `X-Internal-Token` hoặc chỉ bind localhost
- Dùng parameterized query qua SQLAlchemy — không concat string SQL

---

## 10. Yêu cầu cho Claude khi implement

### Thứ tự implement (theo phase)

**Phase 1 — Nền tảng (làm trước)**
1. Setup FastAPI project + SQLAlchemy + Alembic
2. Tạo toàn bộ DB schema (migration đầu tiên)
3. Auth: POST /auth/register, POST /auth/login, GET /auth/me
4. Script import question_bank từ file JSON
5. Diagnostic flow: POST /diagnostic/start, /answer, /finish, /result
6. Frontend: Auth pages → Onboarding → Diagnostic → DiagnosticResult

**Phase 2 — Cá nhân hóa**
7. RecommendationService: tính weakness_score, tạo practice_plan
8. Practice flow: POST /practice/plan, /answer, /finish, /result
9. Dashboard với WeaknessChart
10. Frontend: Dashboard → Practice → PracticeResult

**Phase 3 — Mở rộng**
11. MLGateway service + POST /ml/classify + POST /ml/generate
12. Tích hợp generation vào RecommendationService khi question_bank không đủ
13. T2 vocab gaps (VocabGapPanel)
14. Admin panel

### Quy tắc khi không chắc
- Nếu file model AI chưa có trong `models_ai/` → mock MLGateway trả kết quả cố định, comment rõ chỗ cần thay thế
- Nếu `diagnostic_blueprints` chưa có data → tự động stratified random từ `question_bank` theo label + level
- Nếu `question_bank` không đủ câu cho quota → giảm target_count xuống thay vì báo lỗi

### Không làm
- Không implement gamification, leaderboard, mobile app
- Không implement ôn các dạng bài JLPT khác ngoài Word Formation
- Không thêm feature ngoài danh sách F01–F14
- Không dùng Redux — React Context đủ cho scope này
- Không viết unit test trừ khi được yêu cầu rõ ràng

### Môi trường
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+ (hoặc SQLite cho dev local)
- File model AI đặt tại `backend/models_ai/bert_3class/` và `backend/models_ai/bert_2class/`

---

## 11. Biến môi trường (.env)

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/jlpt_wf

# Auth
SECRET_KEY=your-secret-key-min-32-chars
ACCESS_TOKEN_EXPIRE_HOURS=8

# ML
ML_INTERNAL_TOKEN=internal-token-for-ml-routes
BERT_3CLASS_PATH=models_ai/bert_3class
BERT_2CLASS_PATH=models_ai/bert_2class

# App
ENVIRONMENT=development  # development | production
```

---

*Tài liệu này mô tả đầy đủ hệ thống cần triển khai. Mọi quyết định thiết kế quan trọng đã được chốt ở đây — chỉ thay đổi khi có lý do kỹ thuật rõ ràng.*
