from pathlib import Path

from fluxora.sync import plan_changes, sync_vault
from tests.fakes import FakeAI, FakeStore, fake_vector
from tests.test_vault import escrever


def test_plan_changes():
    assert plan_changes({"a": "1", "b": "2", "c": "3"}, {"b": "2", "c": "X", "d": "4"}) == (["a"], ["c"], ["d"])


def test_primeira_sync_cria(tmp_path):
    escrever(tmp_path, "A.md", "# A\nprazo de garantia"); escrever(tmp_path, "Sub/B.md", "texto")
    store, ai = FakeStore(), FakeAI()
    r = sync_vault("t", tmp_path, store, ai)
    assert (r.created, r.errors) == (2, 0) and set(store.note_hashes("t")) == {"A.md", "Sub/B.md"}
    assert store.sync_runs[-1] is r


def test_sem_mudanca_nao_gera_embedding(tmp_path):
    escrever(tmp_path, "A.md", "x"); store, ai = FakeStore(), FakeAI()
    sync_vault("t", tmp_path, store, ai); antes = ai.embed_calls
    r = sync_vault("t", tmp_path, store, ai)
    assert (r.unchanged, r.created, ai.embed_calls) == (1, 0, antes)


def test_alterada_substitui_trechos(tmp_path):
    escrever(tmp_path, "A.md", "velho"); store, ai = FakeStore(), FakeAI()
    sync_vault("t", tmp_path, store, ai); escrever(tmp_path, "A.md", "novo")
    assert sync_vault("t", tmp_path, store, ai).updated == 1
    assert [h.content for h in store.search("t", fake_vector("novo"), k=5)] == ["novo"]


def test_apagada_sai(tmp_path):
    escrever(tmp_path, "A.md", "x"); store, ai = FakeStore(), FakeAI()
    sync_vault("t", tmp_path, store, ai); (tmp_path / "A.md").unlink()
    assert sync_vault("t", tmp_path, store, ai).removed == 1 and store.note_hashes("t") == {}


def test_privada_nunca_entra(tmp_path):
    escrever(tmp_path, "P.md", "---\nprivado: true\n---\nsegredo")
    store = FakeStore(); r = sync_vault("t", tmp_path, store, FakeAI())
    assert (r.skipped, r.created) == (1, 0) and store.note_hashes("t") == {}


def test_vira_privada_sai(tmp_path):
    escrever(tmp_path, "P.md", "segredo"); store, ai = FakeStore(), FakeAI()
    sync_vault("t", tmp_path, store, ai); escrever(tmp_path, "P.md", "---\nprivado: true\n---\nsegredo")
    r = sync_vault("t", tmp_path, store, ai)
    assert (r.removed, r.skipped) == (1, 1) and store.note_hashes("t") == {}


def test_frontmatter_quebrado_remove_e_conta_erro(tmp_path):
    escrever(tmp_path, "A.md", "x"); store, ai = FakeStore(), FakeAI()
    sync_vault("t", tmp_path, store, ai); escrever(tmp_path, "A.md", "---\nprivado: [true\n---\nx")
    r = sync_vault("t", tmp_path, store, ai)
    assert (r.errors, r.removed) == (1, 1) and r.error_details[0]["path"] == "A.md"
    assert store.note_hashes("t") == {}


def test_falha_de_ia_nao_para_as_outras(tmp_path):
    escrever(tmp_path, "A.md", "x"); escrever(tmp_path, "B.md", "y")
    r = sync_vault("t", tmp_path, FakeStore(), FakeAI(fail_titles={"A"}))
    assert (r.errors, r.created) == (1, 1)


def test_nota_vazia_entra_sem_trechos_e_nao_repete(tmp_path):
    escrever(tmp_path, "V.md", "---\ntags: [x]\n---\n"); store, ai = FakeStore(), FakeAI()
    assert sync_vault("t", tmp_path, store, ai).created == 1
    assert sync_vault("t", tmp_path, store, ai).unchanged == 1


def test_pasta_inexistente(tmp_path):
    r = sync_vault("t", tmp_path / "nao-existe", FakeStore(), FakeAI())
    assert r.errors == 1 and "não encontrada" in r.error_details[0]["erro"]


def test_cofre_de_demonstracao_pula_a_privada():
    raiz = Path(__file__).resolve().parent.parent / "vaults/empresa"
    store = FakeStore(); r = sync_vault("empresa", raiz, store, FakeAI())
    assert (r.created, r.skipped, r.errors) == (11, 1, 0)
    assert "Interno/Margens e Fornecedores.md" not in store.note_hashes("empresa")
