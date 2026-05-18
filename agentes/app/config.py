from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


def _to_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _to_int(value: str | None, default: int) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _to_float(value: str | None, default: float) -> float:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    app_host: str
    app_port: int
    debug: bool

    groq_api_key: str
    groq_model: str
    groq_temperature: float

    catalog_api_url: str
    faq_api_url: str
    recommendation_api_url: str

    request_timeout_seconds: int
    memory_window_turns: int
    max_plan_steps: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_name=os.getenv("AGENTES_APP_NAME", "gm-agentes-service").strip(),
            app_env=os.getenv("AGENTES_APP_ENV", "development").strip(),
            app_host=os.getenv("AGENTES_HOST", "127.0.0.1").strip(),
            app_port=_to_int(os.getenv("AGENTES_PORT"), 8011),
            debug=_to_bool(os.getenv("AGENTES_DEBUG"), True),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
            groq_temperature=_to_float(os.getenv("GROQ_TEMPERATURE"), 0.2),
            catalog_api_url=os.getenv(
                "CATALOG_API_URL",
                "https://gmcomponents.onrender.com/backend/products/",
            ).strip(),
            faq_api_url=os.getenv(
                "FAQ_API_URL",
                "http://127.0.0.1:8787/api/faq",
            ).strip(),
            recommendation_api_url=os.getenv(
                "RECOMMENDATION_API_URL",
                "http://127.0.0.1:4000/api/recommendations/chat",
            ).strip(),
            request_timeout_seconds=_to_int(
                os.getenv("AGENTES_REQUEST_TIMEOUT_SECONDS"),
                20,
            ),
            memory_window_turns=_to_int(
                os.getenv("AGENTES_MEMORY_WINDOW_TURNS"),
                8,
            ),
            max_plan_steps=_to_int(
                os.getenv("AGENTES_MAX_PLAN_STEPS"),
                6,
            ),
        )

    @property
    def groq_enabled(self) -> bool:
        return bool(self.groq_api_key)


settings = Settings.from_env()
