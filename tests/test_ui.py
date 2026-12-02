from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "ui" / "app.py"


def test_api_fora_do_ar_mostra_aviso(monkeypatch):
    monkeypatch.setenv("API_URL", "http://127.0.0.1:9")
    at = AppTest.from_file(str(APP)).run(timeout=15)
    assert "Não consegui falar com a API" in at.error[0].value
