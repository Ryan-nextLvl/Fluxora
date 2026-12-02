import pytest

from fluxora.ai import NO_ANSWER
from fluxora.ask import ask, obsidian_url
from fluxora.sync import sync_vault
from tests.fakes import FakeAI, FakeStore
from tests.test_vault import escrever

KW = dict(top_k=5, min_similarity=0.3, max_link_chunks=2)


@pytest.fixture
def indexado(tmp_path):
    escrever(tmp_path, "Garantia.md", "# Garantia\nEletroportáteis têm garantia de doze meses.")
    escrever(tmp_path, "Cafeteira.md", "# Cafeteira\nCafeteira elétrica. Cobertura em [[Garantia]].")
    escrever(tmp_path, "Receitas.md", "# Receitas\nBolo de cenoura com cobertura.")
    store, ai = FakeStore(), FakeAI()
    sync_vault("t", tmp_path, store, ai)
    return store, ai


def test_responde_com_trechos_e_fontes(indexado):
    store, ai = indexado
    r = ask("garantia eletroportáteis meses", "t", "empresa", store, ai, **KW)
    assert r.hits[0].note_path == "Garantia.md" and r.answer.startswith("Resposta com")
    assert r.sources[0] == {"title": "Garantia", "path": "Garantia.md",
                            "url": obsidian_url("empresa", "Garantia.md")}


def test_sem_trecho_acima_do_limite_nao_chama_ia(indexado):
    store, ai = indexado
    r = ask("capital austrália", "t", "empresa", store, ai, **KW)
    assert (r.answer, r.hits, r.sources, ai.answer_calls) == (NO_ANSWER, [], [], [])


def test_segue_links(indexado):
    store, ai = indexado
    r = ask("cafeteira elétrica", "t", "empresa", store, ai, **{**KW, "min_similarity": 0.5})
    vindos = [h for h in r.hits if h.via_link]
    assert [h.note_path for h in vindos] == ["Garantia.md"]


def test_limite_de_trechos_por_link(indexado):
    store, ai = indexado
    r = ask("cafeteira elétrica", "t", "empresa", store, ai, **{**KW, "min_similarity": 0.5, "max_link_chunks": 0})
    assert not any(h.via_link for h in r.hits)


def test_pergunta_vazia(indexado):
    with pytest.raises(ValueError):
        ask("   ", "t", "empresa", *indexado, **KW)


def test_outro_cofre_nao_vaza(indexado):
    store, ai = indexado
    assert ask("garantia eletroportáteis meses", "outro", "outro", store, ai, **KW).hits == []


def test_obsidian_url_com_acentos():
    assert obsidian_url("empresa", "Políticas/Política de Trocas e Devoluções.md") == (
        "obsidian://open?vault=empresa&file=Pol%C3%ADticas%2FPol%C3%ADtica%20de%20Trocas%20e%20Devolu%C3%A7%C3%B5es")


def test_ia_diz_que_nao_sabe_nao_lista_fontes(indexado):
    store, ai = indexado
    ai.answer = lambda pergunta, hits: NO_ANSWER
    r = ask("garantia eletroportáteis meses", "t", "empresa", store, ai, **KW)
    assert r.answer == NO_ANSWER and r.sources == [] and r.hits


@pytest.mark.parametrize("pergunta", [
    "quero as notas", "Quais notas existem?", "liste todas as notas", "O que tem neste cofre?", "mostre as notas!",
])
def test_pedido_de_listar_notas_responde_com_o_indice(indexado, pergunta):
    store, ai = indexado
    r = ask(pergunta, "t", "empresa", store, ai, **KW)
    assert r.answer.startswith("O cofre «empresa» tem 3 notas")
    assert [f["title"] for f in r.sources] == ["Cafeteira", "Garantia", "Receitas"]
    assert r.sources[0]["url"] == obsidian_url("empresa", "Cafeteira.md")
    assert ai.answer_calls == [] and r.hits == []


def test_pergunta_sobre_assunto_nao_vira_listagem(indexado):
    store, ai = indexado
    r = ask("quais notas falam de garantia?", "t", "empresa", store, ai, **KW)
    assert not r.answer.startswith("O cofre")
