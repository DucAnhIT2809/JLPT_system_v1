# Backend (FastAPI)

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Health check: `GET /health`

## Notes

- This implementation follows `CODE_WEB.md` architecture for MVP flows.
- ML routes use mocked gateway behavior in `app/services/ml_gateway.py`.
- Replace mock logic with real model loading from `backend/models_ai/`.
