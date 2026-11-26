import math

import pytest

from fluxora.ai import GeminiClient
from fluxora.config import ConfigError, load_settings
from fluxora.models import SearchHit

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def gemini():
    try:
        s = load_settings()
    except ConfigError as erro:
        pytest.skip(f".env incompleto: {erro}")
    return GeminiClient(s.gemini_api_key, s.embed_model, s.chat_model, s.embed_dim)


def test_embed_documents_um_vetor_normalizado_por_texto(gemini):
    vetores = gemini.embed_documents("Teste", ["um", "dois"])
    assert len(vetores) == 2
    for v in vetores:
        assert len(v) == 768 and 0.99 <= math.sqrt(sum(x * x for x in v)) <= 1.01


def test_embed_query(gemini):
    assert len(gemini.embed_query("teste")) == 768


def test_answer_usa_o_contexto(gemini):
    resposta = gemini.answer("Qual o prazo?", [SearchHit("g.md", "Garantia", None, "O prazo é de 12 meses.", 0.9)])
    assert "12" in resposta
