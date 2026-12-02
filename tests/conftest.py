import pytest
from fastapi.testclient import TestClient

from fluxora.api import create_app
from fluxora.config import Settings
from tests.fakes import FakeAI, FakeStore
from tests.test_vault import escrever


def settings_para(raiz) -> Settings:
    return Settings(
        gemini_api_key="k",
        database_url="postgresql://x",
        sync_secret="s" * 16,
        vaults={"empresa": raiz},
        min_similarity=0.3,
    )


@pytest.fixture
def tmp_cofre(tmp_path):
    escrever(tmp_path, "Garantia.md", "# Garantia\nEletroportáteis têm garantia de doze meses.")
    escrever(tmp_path, "Receitas.md", "# Receitas\nBolo de cenoura com cobertura.")
    return tmp_path


@pytest.fixture
def cliente(tmp_cofre):
    return TestClient(create_app(settings_para(tmp_cofre), FakeStore(), FakeAI()))
