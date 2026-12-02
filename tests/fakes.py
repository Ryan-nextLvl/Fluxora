import math
import re
import zlib

from fluxora.ai import AIError
from fluxora.models import Chunk, Note, SearchHit, SyncReport

DIM = 256


def fake_vector(text: str) -> list[float]:
    vetor = [0.0] * DIM
    for palavra in re.findall(r"\w+", text.lower()):
        if len(palavra) >= 4:
            vetor[zlib.crc32(palavra.encode()) % DIM] += 1.0
    norma = math.sqrt(sum(x * x for x in vetor))
    return [x / norma for x in vetor] if norma else vetor


def _cosseno(a: list[float], b: list[float]) -> float:
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if not na or not nb:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


class FakeAI:
    def __init__(self, fail_titles=frozenset(), answer_error: Exception | None = None):
        self.fail_titles = fail_titles
        self.answer_error = answer_error
        self.embed_calls = 0
        self.answer_calls: list = []

    def embed_documents(self, title: str, texts: list[str]) -> list[list[float]]:
        self.embed_calls += 1
        if title in self.fail_titles:
            raise AIError(f"falha simulada em {title}")
        return [fake_vector(title + " " + t) for t in texts]

    def embed_query(self, question: str) -> list[float]:
        return fake_vector(question)

    def answer(self, question: str, hits: list[SearchHit]) -> str:
        self.answer_calls.append((question, hits))
        if self.answer_error:
            raise self.answer_error
        return "Resposta com " + ", ".join(h.note_title for h in hits)


class FakeStore:
    def __init__(self):
        self.notes: dict[tuple[str, str], Note] = {}
        self.chunks: dict[tuple[str, str], list[tuple[Chunk, list[float]]]] = {}
        self.sync_runs: list[SyncReport] = []

    def note_hashes(self, vault: str) -> dict[str, str]:
        return {path: n.content_hash for (v, path), n in self.notes.items() if v == vault}

    def upsert_note(self, vault, note, chunks, embeddings) -> None:
        assert len(chunks) == len(embeddings)
        self.notes[(vault, note.path)] = note
        self.chunks[(vault, note.path)] = list(zip(chunks, embeddings))

    def list_notes(self, vault: str) -> list[tuple[str, str]]:
        return sorted((path, n.title) for (v, path), n in self.notes.items() if v == vault)

    def delete_note(self, vault: str, path: str) -> None:
        self.notes.pop((vault, path), None)
        self.chunks.pop((vault, path), None)

    def record_sync(self, report: SyncReport) -> None:
        self.sync_runs.append(report)

    def search(self, vault, embedding, k, note_paths=None) -> list[SearchHit]:
        achados = []
        for (v, path), pares in self.chunks.items():
            if v != vault or (note_paths is not None and path not in note_paths):
                continue
            nota = self.notes[(v, path)]
            for chunk, vetor in pares:
                achados.append(SearchHit(path, nota.title, chunk.heading, chunk.text, _cosseno(embedding, vetor)))
        achados.sort(key=lambda h: (-h.similarity, h.note_path))
        return achados[:k]

    def linked_paths(self, vault: str, from_paths: list[str]) -> list[str]:
        alvos = set()
        for path in from_paths:
            nota = self.notes.get((vault, path))
            if nota:
                alvos.update(alvo.lower() for alvo in nota.links)
        return sorted(
            path for (v, path), n in self.notes.items()
            if v == vault and path not in from_paths and n.title.lower() in alvos
        )

    def status(self) -> dict[str, dict]:
        resultado: dict[str, dict] = {}
        for (v, _), _n in self.notes.items():
            resultado.setdefault(v, {"notes": 0, "chunks": 0, "last_sync": None})["notes"] += 1
        for (v, _), pares in self.chunks.items():
            resultado[v]["chunks"] += len(pares)
        return resultado

    def close(self) -> None:
        pass
