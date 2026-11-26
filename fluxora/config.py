import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

NOME_DE_COFRE = re.compile(r"^[a-z0-9_-]+$")
OBRIGATORIAS = ("GEMINI_API_KEY", "DATABASE_URL", "SYNC_SECRET", "FLUXORA_VAULTS")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    database_url: str
    sync_secret: str
    vaults: dict[str, Path]
    embed_model: str = "gemini-embedding-2"
    chat_model: str = "gemini-3.5-flash-lite"
    embed_dim: int = 768
    top_k: int = 5
    min_similarity: float = 0.55
    max_link_chunks: int = 2
    max_chunk_chars: int = 1500


def parse_vaults(raw: str, base_dir: Path) -> dict[str, Path]:
    vaults = {}
    for item in raw.split(";"):
        if not item.strip():
            continue
        nome, sep, caminho = item.partition("=")
        nome, caminho = nome.strip(), caminho.strip()
        if not sep or not caminho:
            raise ConfigError(f"FLUXORA_VAULTS: use nome=caminho, recebido {item!r}")
        if not NOME_DE_COFRE.match(nome):
            raise ConfigError(f"FLUXORA_VAULTS: nome de cofre inválido {nome!r} (use a-z, 0-9, _ ou -)")
        pasta = Path(caminho)
        vaults[nome] = pasta if pasta.is_absolute() else base_dir / pasta
    if not vaults:
        raise ConfigError("FLUXORA_VAULTS não tem nenhum cofre")
    return vaults


def load_settings(env: Mapping[str, str] | None = None, base_dir: Path = PROJECT_ROOT) -> Settings:
    if env is None:
        load_dotenv(base_dir / ".env")
        env = os.environ

    faltando = [nome for nome in OBRIGATORIAS if not env.get(nome, "").strip()]
    if faltando:
        raise ConfigError(f"Variáveis obrigatórias ausentes no .env: {', '.join(faltando)}")
    if len(env["SYNC_SECRET"]) < 16:
        raise ConfigError("SYNC_SECRET precisa ter pelo menos 16 caracteres")

    extras = {}
    if env.get("GEMINI_EMBED_MODEL"):
        extras["embed_model"] = env["GEMINI_EMBED_MODEL"]
    if env.get("GEMINI_CHAT_MODEL"):
        extras["chat_model"] = env["GEMINI_CHAT_MODEL"]
    if env.get("FLUXORA_MIN_SIMILARITY"):
        extras["min_similarity"] = float(env["FLUXORA_MIN_SIMILARITY"])
    if env.get("FLUXORA_TOP_K"):
        extras["top_k"] = int(env["FLUXORA_TOP_K"])

    return Settings(
        gemini_api_key=env["GEMINI_API_KEY"],
        database_url=env["DATABASE_URL"],
        sync_secret=env["SYNC_SECRET"],
        vaults=parse_vaults(env["FLUXORA_VAULTS"], base_dir),
        **extras,
    )
