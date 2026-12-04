"""Central configuration, read once from environment / .env."""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    # The single model used by the whole application.
    model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    origins: list = field(default_factory=lambda: [
        o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()
    ])
    max_followups: int = 2          # STRICT product rule
    max_image_bytes: int = 8 * 1024 * 1024


settings = Settings()
