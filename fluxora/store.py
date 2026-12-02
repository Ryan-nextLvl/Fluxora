import numpy
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from fluxora.models import Chunk, Note, SearchHit, SyncReport


def _configurar(conn) -> None:
    conn.execute("set search_path to public, extensions")
    register_vector(conn)
    conn.commit()


def _vetor(valores: list[float]) -> numpy.ndarray:
    return numpy.asarray(valores, dtype=numpy.float32)


class PgStore:
    def __init__(self, database_url: str):
        self.pool = ConnectionPool(database_url, min_size=1, max_size=4, open=True, configure=_configurar)

    def close(self) -> None:
        self.pool.close()

    def note_hashes(self, vault: str) -> dict[str, str]:
        with self.pool.connection() as conn:
            linhas = conn.execute("select path, content_hash from notes where vault = %s", (vault,)).fetchall()
        return dict(linhas)

    def upsert_note(self, vault: str, note: Note, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        assert len(chunks) == len(embeddings), "um embedding por trecho"
        with self.pool.connection() as conn:
            with conn.transaction():
                note_id = conn.execute(
                    "insert into notes (vault, path, title, content_hash) values (%s, %s, %s, %s) "
                    "on conflict (vault, path) do update set title = excluded.title, "
                    "content_hash = excluded.content_hash, indexed_at = now() returning id",
                    (vault, note.path, note.title, note.content_hash),
                ).fetchone()[0]
                conn.execute("delete from chunks where note_id = %s", (note_id,))
                conn.execute("delete from links where note_id = %s", (note_id,))
                with conn.cursor() as cur:
                    cur.executemany(
                        "insert into chunks (note_id, idx, heading, content, embedding) values (%s, %s, %s, %s, %s)",
                        [(note_id, c.idx, c.heading, c.text, _vetor(e)) for c, e in zip(chunks, embeddings)],
                    )
                    cur.executemany(
                        "insert into links (note_id, target) values (%s, %s) on conflict do nothing",
                        [(note_id, alvo) for alvo in note.links],
                    )

    def list_notes(self, vault: str) -> list[tuple[str, str]]:
        with self.pool.connection() as conn:
            linhas = conn.execute("select path, title from notes where vault = %s order by path collate \"C\"", (vault,)).fetchall()
        return [(caminho, titulo) for caminho, titulo in linhas]

    def delete_note(self, vault: str, path: str) -> None:
        with self.pool.connection() as conn:
            conn.execute("delete from notes where vault = %s and path = %s", (vault, path))

    def record_sync(self, report: SyncReport) -> None:
        with self.pool.connection() as conn:
            conn.execute(
                "insert into sync_runs (vault, created, updated, removed, unchanged, skipped, errors, error_details) "
                "values (%s, %s, %s, %s, %s, %s, %s, %s)",
                (report.vault, report.created, report.updated, report.removed, report.unchanged,
                 report.skipped, report.errors, Jsonb(report.error_details)),
            )

    def search(self, vault: str, embedding: list[float], k: int,
               note_paths: list[str] | None = None) -> list[SearchHit]:
        consulta = (
            "select n.path, n.title, c.heading, c.content, 1 - (c.embedding <=> %s) as similarity "
            "from chunks c join notes n on n.id = c.note_id where n.vault = %s"
        )
        params: list = [_vetor(embedding), vault]
        if note_paths is not None:
            consulta += " and n.path = any(%s)"
            params.append(note_paths)
        consulta += " order by c.embedding <=> %s limit %s"
        params += [_vetor(embedding), k]
        with self.pool.connection() as conn:
            linhas = conn.execute(consulta, params).fetchall()
        return [SearchHit(path, title, heading, content, float(sim)) for path, title, heading, content, sim in linhas]

    def linked_paths(self, vault: str, from_paths: list[str]) -> list[str]:
        if not from_paths:
            return []
        with self.pool.connection() as conn:
            linhas = conn.execute(
                "select distinct t.path from notes f "
                "join links l on l.note_id = f.id "
                "join notes t on t.vault = f.vault and lower(t.title) = lower(l.target) "
                "where f.vault = %s and f.path = any(%s) and not (t.path = any(%s)) "
                "order by t.path",
                (vault, from_paths, from_paths),
            ).fetchall()
        return [linha[0] for linha in linhas]

    def status(self) -> dict[str, dict]:
        resultado: dict[str, dict] = {}
        with self.pool.connection() as conn:
            for vault, notas in conn.execute("select vault, count(*) from notes group by vault"):
                resultado[vault] = {"notes": notas, "chunks": 0, "last_sync": None}
            for vault, trechos in conn.execute(
                "select n.vault, count(*) from chunks c join notes n on n.id = c.note_id group by n.vault"
            ):
                resultado.setdefault(vault, {"notes": 0, "chunks": 0, "last_sync": None})["chunks"] = trechos
            for linha in conn.execute(
                "select distinct on (vault) vault, finished_at, created, updated, removed, unchanged, skipped, errors "
                "from sync_runs order by vault, finished_at desc"
            ):
                vault, quando, *contadores = linha
                nomes = ["created", "updated", "removed", "unchanged", "skipped", "errors"]
                registro = {"finished_at": quando.isoformat(), **dict(zip(nomes, contadores))}
                resultado.setdefault(vault, {"notes": 0, "chunks": 0, "last_sync": None})["last_sync"] = registro
        return resultado
