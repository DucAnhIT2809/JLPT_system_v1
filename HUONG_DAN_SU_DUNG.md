# Hướng Dẫn Cài Đặt Và Chạy Dự Án JLPT Word Formation

## 1. Mục Đích Dự Án

Dự án giúp học viên luyện dạng bài `word_formation` của JLPT. Luồng chính:

1. Học viên làm bài chẩn đoán từ ngân hàng câu hỏi.
2. Backend lưu đáp án đúng/sai.
3. Model `/ml/classify` phân loại câu sai vào các nhóm `prefix`, `suffix`, `compound_verb`.
4. Hệ thống tạo hồ sơ điểm yếu cho học viên.
5. Model `/ml/generate` sinh thêm câu luyện tập theo nhóm học viên đang yếu. Nếu model generate chậm hoặc lỗi, backend dùng câu fallback để app không bị sập.

## 2. Yêu Cầu Môi Trường

Cần cài trước:

- Python 3.11 trở lên
- Node.js 20 trở lên
- npm
- Git
- SQLite dùng cho chạy local mặc định

Kiểm tra phiên bản:

```bash
python --version
node --version
npm --version
git --version
```

## 3. Thư Viện Backend Cần Cài

File khai báo thư viện backend: `backend/requirements.txt`.

Các thư viện chính:

- `fastapi`: framework API
- `uvicorn[standard]`: chạy server FastAPI
- `sqlalchemy`: ORM làm việc với database
- `alembic`: migration database
- `pydantic`, `pydantic-settings`: validate schema và đọc cấu hình
- `python-jose[cryptography]`: tạo/verify JWT
- `bcrypt`: hash mật khẩu
- `python-multipart`: xử lý form upload/request
- `email-validator`: validate email
- `httpx`: gọi micro model `/ml/classify` và `/ml/generate`

Cài backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Nếu dùng Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 4. Thư Viện Frontend Cần Cài

File khai báo thư viện frontend: `frontend/package.json`.

Các thư viện chính:

- `react`, `react-dom`: xây giao diện
- `react-router-dom`: routing các trang
- `axios`: gọi API backend
- `recharts`: vẽ biểu đồ điểm yếu
- `tailwindcss`, `postcss`, `autoprefixer`: styling
- `typescript`, `vite`: build và dev server
- `@types/lodash`, `@types/react`, `@types/react-dom`: type definitions

Cài frontend:

```bash
cd frontend
npm install
```

## 5. Cấu Hình Backend

Tạo file `.env` từ file mẫu:

```bash
cd backend
cp .env.example .env
```

Các biến quan trọng trong `backend/.env`:

```env
DATABASE_URL=sqlite:///./jlpt_wf.db
SECRET_KEY=your-secret-key-min-32-chars
ACCESS_TOKEN_EXPIRE_HOURS=8
ML_SERVICE_BASE_URL=https://componented-dinorah-contradictively.ngrok-free.dev
ML_CLASSIFY_TIMEOUT_SECONDS=30
ML_GENERATE_TIMEOUT_SECONDS=15
ENVIRONMENT=development
```

Nếu đổi URL ngrok của micro model, sửa `ML_SERVICE_BASE_URL`.

Backend đang gọi:

```bash
POST ${ML_SERVICE_BASE_URL}/ml/classify
POST ${ML_SERVICE_BASE_URL}/ml/generate
```

Payload classify mẫu:

```bash
curl -X POST \
  "${ML_SERVICE_BASE_URL}/ml/classify" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "あの3人、ずいぶん熱心に話し (　 ) いるね。",
    "answer": "こんで"
  }'
```

Payload generate mẫu:

```bash
curl -X POST \
  "${ML_SERVICE_BASE_URL}/ml/generate" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "word": "世代",
    "affix": "代",
    "root": "世",
    "test_purpose": "wordformation_suffix",
    "level": "n2"
  }'
```

## 6. Tạo Và Cập Nhật Database

Chạy migration:

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

Database local mặc định là:

```text
backend/jlpt_wf.db
```

## 7. Chạy Backend

Dự án frontend đang gọi backend ở port `8001`, nên chạy:

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8001
```

Kiểm tra backend:

```bash
curl http://127.0.0.1:8001/health
```

Kết quả đúng:

```json
{"status":"ok"}
```

## 8. Chạy Frontend

Mở terminal khác:

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

Mở trình duyệt:

```text
http://localhost:5173
```

## 9. Build Kiểm Tra Trước Khi Commit

Backend:

```bash
cd backend
source .venv/bin/activate
python -m compileall app
```

Frontend:

```bash
cd frontend
npm run build
```

## 10. Lệnh Chạy Nhanh

Terminal 1:

```bash
cd /Users/ducanh/Downloads/JLPT_DS/backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8001
```

Terminal 2:

```bash
cd /Users/ducanh/Downloads/JLPT_DS/frontend
npm run dev -- --host 0.0.0.0 --port 5173
```

## 11. Lỗi Thường Gặp

### Frontend báo HTTP 500 khi tạo bài AI

Kiểm tra backend log. Nếu thấy `database is locked`, cần chắc backend đang chạy bản mới có SQLite WAL và không giữ transaction khi gọi model.

Kiểm tra health:

```bash
curl http://127.0.0.1:8001/health
```

### Model generate qua ngrok bị chậm

Test trực tiếp:

```bash
curl -m 15 -X POST \
  "https://componented-dinorah-contradictively.ngrok-free.dev/ml/generate" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "word": "世代",
    "affix": "代",
    "root": "世",
    "test_purpose": "wordformation_suffix",
    "level": "n2"
  }'
```

Nếu timeout, backend sẽ fallback để web vẫn dùng được.

### Port 8001 hoặc 5173 đã bị chiếm

Kiểm tra process:

```bash
lsof -nP -iTCP:8001 -sTCP:LISTEN
lsof -nP -iTCP:5173 -sTCP:LISTEN
```

## 12. Đẩy Code Lên GitHub

Kiểm tra trạng thái:

```bash
git status -sb
```

Stage các file cần commit:

```bash
git add HUONG_DAN_SU_DUNG.md
git add .gitignore backend/.env.example backend/app frontend/package.json frontend/package-lock.json frontend/src frontend/tailwind.config.js
```

Commit:

```bash
git commit -m "update jlpt word formation flow"
```

Push lên GitHub:

```bash
git push origin main
```

Nếu máy chưa đăng nhập GitHub, cần cấu hình GitHub token hoặc đăng nhập bằng GitHub CLI:

```bash
gh auth login
```
