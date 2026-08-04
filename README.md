# JLPT Word Formation Learning System

Hệ thống web hỗ trợ luyện dạng bài **Hình thành từ (語形成 / Word Formation)** trong kỳ thi JLPT. Ứng dụng kết hợp bài chẩn đoán, phân loại câu hỏi bằng BERT, sinh câu hỏi luyện tập và điều chỉnh nội dung theo điểm yếu của từng người học.

## Chức năng chính

- Đăng ký, đăng nhập và lưu phiên bằng cookie.
- Chọn cấp độ JLPT mục tiêu từ N1 đến N5.
- Làm bài chẩn đoán 21 câu từ ngân hàng câu hỏi.
- Phân tích kết quả theo ba nhóm kiến thức:
  - `prefix`: tiền tố.
  - `suffix`: hậu tố.
  - `compound_verb`: động từ ghép.
- Tạo bài luyện tập cá nhân hóa theo tỷ lệ sai của người học.
- Theo dõi lịch sử, điểm số, điểm yếu và khoảng trống từ vựng.
- Quản trị và nhập ngân hàng câu hỏi.

## Thành phần AI

### 1. Phân loại dạng câu hỏi

Classifier nhận câu hỏi tiếng Nhật cùng đáp án và trả về nhãn dự đoán kèm độ tin cậy.

- Model nền: [`tohoku-nlp/bert-base-japanese-v2`](https://huggingface.co/tohoku-nlp/bert-base-japanese-v2).
- Kiến trúc: `AutoModelForSequenceClassification` được fine-tune với ba lớp đầu ra.
- Dữ liệu huấn luyện và đánh giá nằm trong thư mục `data/`.
- Notebook chính: `eUphinh-thanh-tu-label-classifier.ipynb`.
- API nội bộ: `POST /ml/classify`.

Notebook hiện có ghi nhận accuracy khoảng `85.7%` trên tập đánh giá và `95.65%` trên một tập inference riêng. Các con số này phụ thuộc vào cách chia dữ liệu và không nên được hiểu là kết quả benchmark độc lập.

### 2. Sinh câu hỏi

Generator nhận cấp độ JLPT, loại câu hỏi và dữ liệu từ vựng đầu vào để tạo:

- Một câu tiếng Nhật có chỗ trống.
- Một đáp án đúng và ba đáp án nhiễu.
- Nhãn mục tiêu và thông tin kiểm tra chất lượng.

Backend gọi generator qua `POST /ml/generate`. Microservice được tài liệu dự án mô tả là hệ thống **Multi-Agent**, nhưng source code và tên LLM nền của microservice không nằm trong repository này. Vì vậy không nên khẳng định generator sử dụng Gemini, GPT hoặc Claude khi chưa có cấu hình từ dịch vụ bên ngoài.

Nếu microservice không khả dụng hoặc phản hồi không hợp lệ, gateway sử dụng một số câu mẫu cố định làm fallback.

### 3. Cá nhân hóa bài luyện tập

Phần đề xuất không sử dụng một model học máy riêng. Backend tính trọng số từ:

- Tỷ lệ trả lời sai theo từng nhãn.
- Thời điểm làm bài gần nhất.
- Cấp độ JLPT mục tiêu trong hồ sơ người học.

Nhãn có tỷ lệ sai cao được phân bổ nhiều câu hơn. Câu do generator tạo được classifier kiểm tra lại; câu sai nhãn hoặc có confidence thấp sẽ được thay bằng câu từ ngân hàng đề nếu có.

## Luồng hoạt động

```text
Người học
   │
   ▼
React/Vite frontend
   │ HTTP + cookie
   ▼
FastAPI backend ─────► SQLite/PostgreSQL
   │
   ├──► BERT classifier (/ml/classify)
   └──► Multi-Agent generator (/ml/generate)
```

Luồng học chính:

1. Người học chọn cấp độ JLPT và bắt đầu bài chẩn đoán.
2. Backend lấy câu từ `question_bank` và lưu câu trả lời vào `question_attempts`.
3. Khi nộp bài, classifier gán nhãn cho các câu đã làm.
4. Hệ thống cập nhật `learner_label_stats` và tính tỷ lệ sai của từng nhãn.
5. Backend tạo practice plan theo quota điểm yếu.
6. Generator sinh câu luyện tập; classifier xác minh nhãn trước khi câu được sử dụng.
7. Nếu AI không tạo được câu hợp lệ, hệ thống fallback sang `question_bank`.

## Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Recharts |
| Backend | FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | SQLite khi phát triển; PostgreSQL trong `docker-compose.yml` |
| ML | PyTorch/Transformers trong notebook; microservice được gọi qua HTTP |
| Thu thập dữ liệu | Python, BeautifulSoup, Playwright |

## Cấu trúc repository

```text
.
├── backend/                         # FastAPI, database, business logic
│   ├── alembic/                     # Database migrations
│   ├── app/
│   │   ├── routers/                 # Auth, diagnostic, practice, ML, admin
│   │   ├── services/                # ML gateway, profile, recommendation
│   │   └── models/                  # SQLAlchemy models
│   └── scripts/                     # Công cụ nhập dữ liệu
├── frontend/                        # React/Vite application
├── data/                            # Dataset JSONL cho classifier
├── scrapers/                        # Các nguồn thu thập dữ liệu JLPT
├── src_model_htt_classifier/        # Notebook thử nghiệm classifier
├── eUphinh-thanh-tu-label-classifier.ipynb
└── docker-compose.yml
```

## Chạy dự án cục bộ

### Yêu cầu

- Python 3.11 trở lên.
- Node.js 20 trở lên.
- npm.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

Kiểm tra backend tại `http://localhost:8001/health`. Swagger UI có tại `http://localhost:8001/docs`.

Trước khi làm bài chẩn đoán, cần nạp dữ liệu vào `question_bank` bằng công cụ import hoặc endpoint quản trị `POST /admin/questions/import`.

### Frontend

Mở terminal khác:

```bash
cd frontend
npm install
npm run dev
```

Ứng dụng chạy tại `http://localhost:5173`. Trong môi trường phát triển, Vite chuyển tiếp các request `/api` tới backend ở cổng `8001`.

## Biến môi trường backend

Sao chép `backend/.env.example` thành `backend/.env` và kiểm tra các biến sau:

| Biến | Mục đích |
|---|---|
| `DATABASE_URL` | Chuỗi kết nối SQLite hoặc PostgreSQL |
| `SECRET_KEY` | Khóa ký phiên đăng nhập; bắt buộc thay trong production |
| `ACCESS_TOKEN_EXPIRE_HOURS` | Thời gian hết hạn phiên |
| `ML_INTERNAL_TOKEN` | Token bảo vệ các route `/ml/*` |
| `ML_SERVICE_BASE_URL` | Địa chỉ microservice classifier/generator |
| `ML_CLASSIFY_TIMEOUT_SECONDS` | Timeout cho classifier |
| `ML_GENERATE_TIMEOUT_SECONDS` | Timeout cho generator |
| `CORS_ORIGINS` | Danh sách origin frontend được phép |

Không commit file `.env`, khóa bí mật hoặc thông tin xác thực vào repository.

## API chính

| Nhóm | Endpoint tiêu biểu |
|---|---|
| Authentication | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout` |
| Profile | `GET /me/profile`, `PATCH /me/profile`, `GET /me/weakness` |
| Diagnostic | `POST /diagnostic/start`, `POST /diagnostic/{id}/answer`, `POST /diagnostic/{id}/finish` |
| Practice | `POST /practice/plan`, `GET /practice/plan/{id}`, `POST /practice/{id}/finish` |
| ML nội bộ | `POST /ml/classify`, `POST /ml/generate` |
| Admin | `POST /admin/questions/import`, `GET /admin/questions`, `GET /admin/stats` |

## Thu thập dữ liệu

Cài các dependency ở thư mục gốc:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
python main.py --help
```

Ví dụ:

```bash
python main.py --stream 4 --level N2
python main.py --stream 7 --diagnostic
python main.py --stream 10
```

Chỉ thu thập dữ liệu từ nguồn mà bạn có quyền truy cập và tuân thủ điều khoản sử dụng của website nguồn.

## Giới hạn hiện tại

- Microservice AI được triển khai bên ngoài repository nên cần cấu hình `ML_SERVICE_BASE_URL` hợp lệ.
- Tên model nền của generator chưa được lưu trong source code dự án.
- Khi dịch vụ ML lỗi, fallback chỉ nhằm giữ luồng ứng dụng hoạt động, không có chất lượng tương đương model thật.
- Repository chưa có test suite tự động hoàn chỉnh.
