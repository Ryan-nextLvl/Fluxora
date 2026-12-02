import os
import uuid

import pytest
from dotenv import load_dotenv

from fluxora.config import PROJECT_ROOT
from fluxora.models import Chunk, Note, SyncReport
from fluxora.store import PgStore

pytestmark = pytest.mark.integration


def um(i: int) -> list[float]:
    v = [0.0] * 768
    v[i] = 1.0
    return v


@pytest.fixture(scope="module")
def store():
    load_dotenv(PROJECT_ROOT / ".env")
    url = os.environ.get("DATABASE_URL", "")
    if not url or "SEU_PROJETO" in url or "HOST_DO_SESSION_POOLER" in url:
        pytest.skip("DATABASE_URL não configurada no .env")
    s = PgStore(url)
    yield s
    s.close()


@pytest.fixture
def cofre(store):
    nome = f"teste_{uuid.uuid4().hex[:8]}"
    yield nome
    with store.pool.connection() as conn:
        conn.execute("delete from notes where vault = %s", (nome,))
        conn.execute("delete from sync_runs where vault = %s", (nome,))


def nota(path, title, links=(), h="h1"):
    return Note(path, title, "corpo", False, list(links), h)


def test_upsert_e_hashes(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A"), [Chunk(0, None, "x"), Chunk(1, "S", "y")], [um(0), um(1)])
    assert store.note_hashes(cofre) == {"a.md": "h1"}


def test_busca_mais_parecido(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A"), [Chunk(0, None, "x"), Chunk(1, "S", "y")], [um(0), um(1)])
    hit = store.search(cofre, um(1), k=1)[0]
    assert (hit.note_path, hit.content, hit.heading) == ("a.md", "y", "S") and abs(hit.similarity - 1) < 1e-6


def test_reupsert_substitui_trechos(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A"), [Chunk(0, None, "x"), Chunk(1, None, "y")], [um(0), um(1)])
    store.upsert_note(cofre, nota("a.md", "A", h="h2"), [Chunk(0, None, "z")], [um(2)])
    assert [h.content for h in store.search(cofre, um(2), k=10)] == ["z"]
    assert store.note_hashes(cofre) == {"a.md": "h2"}


def test_delete_remove_tudo(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A"), [Chunk(0, None, "x")], [um(0)])
    store.delete_note(cofre, "a.md")
    assert store.note_hashes(cofre) == {} and store.search(cofre, um(0), k=5) == []


def test_busca_filtrada_e_isolada_por_cofre(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A"), [Chunk(0, None, "x")], [um(0)])
    store.upsert_note(cofre, nota("b.md", "B"), [Chunk(0, None, "y")], [um(0)])
    assert [h.note_path for h in store.search(cofre, um(0), k=5, note_paths=["b.md"])] == ["b.md"]
    assert store.search(cofre + "_outro", um(0), k=5) == []


def test_links_pelo_titulo_sem_caixa(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A", links=["garantia"]), [Chunk(0, None, "x")], [um(0)])
    store.upsert_note(cofre, nota("Políticas/Garantia.md", "Garantia"), [Chunk(0, None, "y")], [um(1)])
    assert store.linked_paths(cofre, ["a.md"]) == ["Políticas/Garantia.md"]


def test_registro_e_status(store, cofre):
    store.upsert_note(cofre, nota("a.md", "A"), [Chunk(0, None, "x")], [um(0)])
    store.record_sync(SyncReport(cofre, created=1))
    st = store.status()[cofre]
    assert (st["notes"], st["chunks"], st["last_sync"]["created"]) == (1, 1, 1)


def test_rls_ligado(store):
    with store.pool.connection() as conn:
        linhas = conn.execute("select relname, relrowsecurity from pg_class "
                              "where relname in ('notes','chunks','links','sync_runs')").fetchall()
    assert dict(linhas) == {"notes": True, "chunks": True, "links": True, "sync_runs": True}


def test_lista_de_notas(store, cofre):
    store.upsert_note(cofre, nota("b.md", "B"), [Chunk(0, None, "x")], [um(0)])
    store.upsert_note(cofre, nota("Sub/a.md", "A"), [Chunk(0, None, "y")], [um(1)])
    assert store.list_notes(cofre) == [("Sub/a.md", "A"), ("b.md", "B")]
    assert store.list_notes(cofre + "_outro") == []
