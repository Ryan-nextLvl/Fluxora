from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "ui" / "app.py"


def test_api_fora_do_ar_mostra_aviso(monkeypatch):
    monkeypatch.setenv("API_URL", "http://127.0.0.1:9")
    at = AppTest.from_file(str(APP)).run(timeout=15)
    assert "Não consegui falar com a API" in at.error[0].value


class _Resposta:
    def __init__(self, dados, status=200):
        self._dados, self.status_code = dados, status

    def json(self):
        return self._dados

    def raise_for_status(self):
        pass


def _com_api_falsa(monkeypatch, resposta_ask):
    import requests

    status = {"vaults": [{"name": "empresa", "notes": 11, "chunks": 31, "last_sync": None}]}
    monkeypatch.setattr(requests, "get", lambda *a, **k: _Resposta(status))
    monkeypatch.setattr(requests, "post", lambda *a, **k: _Resposta(resposta_ask))
    return AppTest.from_file(str(APP)).run(timeout=15)


def test_exemplo_clicavel_e_resposta(monkeypatch):
    ask = {"answer": "Sim, em até 7 dias.", "sources": [], "chunks": []}
    at = _com_api_falsa(monkeypatch, ask)
    assert any("Abri a caixa" in b.label for b in at.button)
    at.button[0].click().run(timeout=15)
    assert "Sim, em até 7 dias." in [m.value for m in at.markdown]


def test_dica_quando_nao_encontra(monkeypatch):
    ask = {"answer": "Não encontrei isso nas notas.", "sources": [], "chunks": []}
    at = _com_api_falsa(monkeypatch, ask)
    at.button[0].click().run(timeout=15)
    assert any("só responde com o que está escrito nas notas" in i.value for i in at.info)
