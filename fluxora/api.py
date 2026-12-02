import hmac
import threading
from dataclasses import asdict

import psycopg
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, field_validator

from fluxora.ai import AIError, GeminiClient
from fluxora.ask import ask
from fluxora.config import Settings, load_settings
from fluxora.store import PgStore
from fluxora.sync import sync_vault

BANCO_INDISPONIVEL = "Banco de dados indisponível"


class AskBody(BaseModel):
    vault: str
    question: str

    @field_validator("question")
    @classmethod
    def pergunta_nao_vazia(cls, valor: str) -> str:
        valor = valor.strip()
        if not valor:
            raise ValueError("A pergunta está vazia.")
        return valor


def create_app(settings: Settings, store, ai) -> FastAPI:
    app = FastAPI(title="Fluxora")
    app.state.sync_lock = threading.Lock()

    @app.post("/sync")
    def sincronizar(x_sync_secret: str | None = Header(default=None)):
        if x_sync_secret is None or not hmac.compare_digest(
            x_sync_secret.encode(), settings.sync_secret.encode()
        ):
            raise HTTPException(status_code=401, detail="Segredo inválido")
        if not app.state.sync_lock.acquire(blocking=False):
            raise HTTPException(status_code=409, detail="Sincronização já em andamento")
        try:
            relatorios = [
                sync_vault(nome, pasta, store, ai, settings.max_chunk_chars)
                for nome, pasta in settings.vaults.items()
            ]
        except psycopg.OperationalError as erro:
            raise HTTPException(status_code=503, detail=BANCO_INDISPONIVEL) from erro
        finally:
            app.state.sync_lock.release()
        return {"vaults": [asdict(r) for r in relatorios], "errors": sum(r.errors for r in relatorios)}

    @app.post("/ask")
    def perguntar(corpo: AskBody):
        pasta = settings.vaults.get(corpo.vault)
        if pasta is None:
            raise HTTPException(status_code=404, detail=f"Cofre não configurado: {corpo.vault}")
        try:
            resultado = ask(
                corpo.question, corpo.vault, pasta.name, store, ai,
                top_k=settings.top_k,
                min_similarity=settings.min_similarity,
                max_link_chunks=settings.max_link_chunks,
            )
        except AIError as erro:
            raise HTTPException(status_code=503, detail=str(erro)) from erro
        except psycopg.OperationalError as erro:
            raise HTTPException(status_code=503, detail=BANCO_INDISPONIVEL) from erro
        return {
            "answer": resultado.answer,
            "sources": resultado.sources,
            "chunks": [asdict(hit) for hit in resultado.hits],
        }

    @app.get("/status")
    def estado():
        try:
            no_banco = store.status()
        except psycopg.OperationalError as erro:
            raise HTTPException(status_code=503, detail=BANCO_INDISPONIVEL) from erro
        vazio = {"notes": 0, "chunks": 0, "last_sync": None}
        return {"vaults": [{"name": nome, **no_banco.get(nome, vazio)} for nome in settings.vaults]}

    return app


def build_app() -> FastAPI:
    settings = load_settings()
    store = PgStore(settings.database_url)
    ai = GeminiClient(settings.gemini_api_key, settings.embed_model, settings.chat_model, settings.embed_dim)
    return create_app(settings, store, ai)
