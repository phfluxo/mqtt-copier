"""Carrega configuração a partir de variáveis de ambiente."""

import os
from pathlib import Path


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


def load_config() -> dict:
    """Lê variáveis de ambiente e retorna um dicionário de configuração."""
    topics = _env("SOURCE_TOPICS", "slc/#")
    source_topics = [t.strip() for t in topics.split(",") if t.strip()]

    remap = _env("REMAP_TOPIC") or None

    try:
        source_port = int(_env("SOURCE_PORT", "1883"))
    except ValueError:
        source_port = 1883

    try:
        target_port = int(_env("TARGET_PORT", "1883"))
    except ValueError:
        target_port = 1883

    try:
        qos = int(_env("QOS", "1"))
    except ValueError:
        qos = 1

    source_user = _env("SOURCE_USERNAME") or None
    source_pass = _env("SOURCE_PASSWORD") or None
    target_user = _env("TARGET_USERNAME") or None
    target_pass = _env("TARGET_PASSWORD") or None

    return {
        "SOURCE_BROKER": _env("SOURCE_BROKER", "localhost"),
        "SOURCE_PORT": source_port,
        "SOURCE_USERNAME": source_user,
        "SOURCE_PASSWORD": source_pass,
        "SOURCE_TOPICS": source_topics,
        "TARGET_BROKER": _env("TARGET_BROKER", "localhost"),
        "TARGET_PORT": target_port,
        "TARGET_USERNAME": target_user,
        "TARGET_PASSWORD": target_pass,
        "REMAP_TOPIC": remap,
        "QOS": min(max(qos, 0), 2),
    }


def load_dotenv_if_present() -> None:
    """Carrega .env do diretório do projeto se existir (para uso sem Docker)."""
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).resolve().parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    except ImportError:
        pass
