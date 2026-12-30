import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

GENERATED = ROOT / "tests" / "generated"
ARTIFACTS = ROOT / "artifacts"


def env(name: str, default: str | None = None) -> str:
    value = (os.getenv(name) or default or "").strip()
    if not value:
        raise RuntimeError(f"Variável obrigatória ausente: {name}")
    return value


def max_reviews() -> int:
    """Número de revisões após a primeira execução (0 = não revisa)."""
    raw = (os.getenv("MAX_REVIEWS") or "15").strip()
    if not raw.isdigit():
        raise RuntimeError(f"MAX_REVIEWS deve ser um inteiro >= 3, recebido: {raw}")
    return int(raw)


def headless() -> bool:
    raw = (os.getenv("HEADLESS") or "true").strip().lower()
    if raw not in ("true", "false"):
        raise RuntimeError(f"HEADLESS deve ser true ou false, recebido: {raw}")
    return raw == "true"
