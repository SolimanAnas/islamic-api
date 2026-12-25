from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Islamic API"
    APP_VERSION: str = "2.0.0"
    APP_DESCRIPTION: str = (
        "Self-hostable Islamic data API: the Quran (Uthmani and QPC Hafs text, 5 translations, "
        "juz/hizb/page structure, mushaf images and ayah coordinates), 4 tafsir books plus "
        "al-Muyassar, 13 hadith collections, Hisn al-Muslim and the daily adhkar, duas, "
        "260 active recitation entries and 173 radio stations, offline prayer times, qibla and the Hijri "
        "calendar, and classical tajweed and Arabic grammar texts. Data originates from the "
        "Zad Al-Muslim app (github.com/SolimanAnas/Tasbee7)."
    )
    APP_URL: str = "https://islamic-api.fly.dev"
    DOCS_URL: str = "/docs"
    REDOC_URL: str = "/redoc"

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    CORS_ORIGINS: list[str] = ["*"]
    CACHE_MAX_AGE: int = 86400

    TAFSIR_DIR: str = str(DATA_DIR / "tafsir")


@lru_cache()
def get_settings() -> Settings:
    return Settings()
