from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite:///./jlpt_wf.db"
    secret_key: str = "change-this-secret-key-min-32-chars"
    access_token_expire_hours: int = 8

    ml_internal_token: str = "internal-token-for-ml-routes"
    ml_service_base_url: str = "https://componented-dinorah-contradictively.ngrok-free.dev"
    ml_classify_timeout_seconds: float = 30.0
    ml_generate_timeout_seconds: float = 120.0
    bert_3class_path: str = "models_ai/bert_3class"
    bert_2class_path: str = "models_ai/bert_2class"

    environment: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"


settings = Settings()
