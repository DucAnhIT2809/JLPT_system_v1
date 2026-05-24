from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import admin, auth, diagnostic, ml, practice, profile

app = FastAPI(title="JLPT WF API")

_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(diagnostic.router)
app.include_router(practice.router)
app.include_router(ml.router)
app.include_router(admin.router)
