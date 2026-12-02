from fastapi.testclient import TestClient

from fluxora.ai import AIError
from fluxora.api import create_app
from tests.conftest import settings_para
from tests.fakes import FakeAI, FakeStore

H = {"X-Sync-Secret": "s" * 16}


def test_sync_sem_segredo(cliente):
    assert cliente.post("/sync").status_code == 401
    assert cliente.post("/sync", headers={"X-Sync-Secret": "errado"}).status_code == 401


def test_sync_ok(cliente):
    r = cliente.post("/sync", headers=H)
    assert r.status_code == 200 and r.json()["vaults"][0]["created"] == 2 and r.json()["errors"] == 0


def test_sync_concorrente_409(cliente):
    cliente.app.state.sync_lock.acquire()
    try:
        assert cliente.post("/sync", headers=H).status_code == 409
    finally:
        cliente.app.state.sync_lock.release()


def test_ask_cofre_desconhecido(cliente):
    assert cliente.post("/ask", json={"vault": "nada", "question": "oi"}).status_code == 404


def test_ask_pergunta_vazia(cliente):
    assert cliente.post("/ask", json={"vault": "empresa", "question": "   "}).status_code == 422


def test_ask_formato(cliente):
    cliente.post("/sync", headers=H)
    j = cliente.post("/ask", json={"vault": "empresa", "question": "garantia meses"}).json()
    assert set(j) == {"answer", "sources", "chunks"} and isinstance(j["chunks"][0]["similarity"], float)


def test_ask_ia_fora_503(tmp_cofre):
    c = TestClient(create_app(settings_para(tmp_cofre), FakeStore(), FakeAI(answer_error=AIError("Limite da IA atingido"))))
    c.post("/sync", headers=H)
    r = c.post("/ask", json={"vault": "empresa", "question": "garantia meses"})
    assert r.status_code == 503 and "Limite" in r.json()["detail"]


def test_status_antes_de_sincronizar(cliente):
    assert cliente.get("/status").json() == {"vaults": [{"name": "empresa", "notes": 0, "chunks": 0, "last_sync": None}]}
