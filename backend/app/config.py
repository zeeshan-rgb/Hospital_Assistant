from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(BACKEND_DIR.parent / ".env"), extra="ignore")

    database_url: str = "postgresql+psycopg://postgres@127.0.0.1:5432/hospital"
    secret_key: str  # required: no default, so a deployment cannot run with a known key
    cookie_secure: bool = False
    trust_proxy: bool = False  # true only when every request arrives through the bundled web server
    session_minutes: int = 480
    storage_dir: Path = BACKEND_DIR / "storage"
    semantic_search: bool = True  # used only if the model is on disk
    model_dir: Path = BACKEND_DIR.parent / ".models"
    max_upload_mb: int = 10
    max_pdf_pages: int = 30
    hospital_timezone: str = "Asia/Kolkata"
    llm_provider: str = "groq"  # "groq", or "none" for offline extractive answers
    llm_model: str = "openai/gpt-oss-120b"
    groq_api_key: str = ""  # without it the assistant stays in extractive mode
    # optional departments, comma separated; leave one out to switch it off in the API and the screens
    features: str = "reception,nursing,laboratory,pharmacy,billing,operations,caregiver"

    @property
    def modules(self) -> set[str]:
        return {m.strip() for m in self.features.split(",") if m.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
