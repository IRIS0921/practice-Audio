from pathlib import Path

from dotenv import dotenv_values

_ENV_PATH = Path(__file__).resolve().parent / ".env"
_env = dotenv_values(_ENV_PATH)


def get(key: str, default: str | None = None) -> str | None:
    """Read configuration from backend/.env only (not system environment)."""
    value = _env.get(key)
    if value is None or value == "":
        return default
    return value
