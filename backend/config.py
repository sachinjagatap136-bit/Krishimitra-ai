"""Application configuration for KrishiMitra."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


def _load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a local .env file without overriding existing env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")

DATA_DIR = Path(os.environ.get("KRISHIMITRA_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path(os.environ.get("KRISHIMITRA_DB_PATH", DATA_DIR / "krishimitra.db"))
SECRET_FILE = DATA_DIR / ".session_secret"

HOST = os.environ.get("KRISHIMITRA_HOST", "127.0.0.1")
PORT = int(os.environ.get("KRISHIMITRA_PORT", "8000"))

# Optional external API keys (never hardcoded; read from env or runtime settings)
RUNTIME_KEYS: dict[str, str] = {
    "gemini_api_key": os.environ.get("GEMINI_API_KEY", "").strip(),
    "gemini_model": os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
    "data_gov_api_key": os.environ.get("DATA_GOV_API_KEY", "").strip(),
}


def get_session_secret() -> bytes:
    """Return a persistent HMAC secret for signing session tokens."""
    env_secret = os.environ.get("KRISHIMITRA_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    if SECRET_FILE.exists():
        return SECRET_FILE.read_text(encoding="utf-8").strip().encode("utf-8")
    generated = secrets.token_hex(32)
    SECRET_FILE.write_text(generated, encoding="utf-8")
    return generated.encode("utf-8")
