"""Configuração do bot — lê variáveis de ambiente (`.env`), sem valores hardcoded."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(Path(__file__).resolve().parent / ".env")


def _parse_ids(valor: str) -> list[int]:
    """Converte '1, 2,3' em [1, 2, 3], ignorando vazios."""
    return [int(i) for i in valor.replace(" ", "").split(",") if i]


class Config:
    """Configurações do projeto, lidas do ambiente na importação."""

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_ALLOWED_USER_IDS = _parse_ids(os.getenv("TELEGRAM_ALLOWED_USER_IDS", ""))

    GITLAB_TOKEN = os.getenv("GITLAB_TOKEN", "")
    GITLAB_USERNAME = os.getenv("GITLAB_USERNAME", "oauth2")
    GIT_REPO_URL = os.getenv(
        "GIT_REPO_URL",
        "https://gitlab.com/paralivre/comunidades-de-tecnologia-pa.git",
    )
    GIT_BRANCH = os.getenv("GIT_BRANCH", "master")
    GIT_USER_NAME = os.getenv("GIT_USER_NAME", "ParaLivre")
    GIT_USER_EMAIL = os.getenv("GIT_USER_EMAIL", "contato@paralivre.org")

    README_PATH = Path(
        os.getenv("README_PATH", str(PROJECT_ROOT / "repositorio" / "README.md"))
    )
    BACKUP_DIR = Path(os.getenv("BACKUP_DIR", str(PROJECT_ROOT / "backup")))
    TIMEZONE = os.getenv("TIMEZONE", "America/Belem")

    # ALTERADO [02/12/2026]: chaves opcionais de LLM para camada assistida
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash")
    LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "25.0"))
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    LLM_FALLBACK_ENABLED = os.getenv("LLM_FALLBACK_ENABLED", "true").strip().lower() in (
        "1",
        "true",
        "sim",
        "yes",
    )

    @classmethod
    def llm_habilitada(cls) -> bool:
        """Retorna True se ao menos uma chave de LLM estiver configurada."""
        return bool(cls.GEMINI_API_KEY or cls.OPENROUTER_API_KEY)

    @classmethod
    def validar(cls) -> list[str]:
        """Retorna a lista de problemas de configuração (lista vazia = tudo ok)."""
        problemas: list[str] = []
        if not cls.TELEGRAM_BOT_TOKEN:
            problemas.append("TELEGRAM_BOT_TOKEN ausente")
        if not cls.TELEGRAM_ALLOWED_USER_IDS:
            problemas.append("TELEGRAM_ALLOWED_USER_IDS ausente")
        return problemas
