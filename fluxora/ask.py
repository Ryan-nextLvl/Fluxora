from dataclasses import dataclass
from urllib.parse import quote

from fluxora.ai import NO_ANSWER
from fluxora.models import SearchHit


@dataclass
class AskResult:
    answer: str
    sources: list[dict[str, str]]
    hits: list[SearchHit]


def obsidian_url(vault_folder: str, note_path: str) -> str:
    sem_extensao = note_path[:-3] if note_path.lower().endswith(".md") else note_path
    return "obsidian://open?vault=" + quote(vault_folder, safe="") + "&file=" + quote(sem_extensao, safe="")


def _fontes(hits: list[SearchHit], vault_folder: str) -> list[dict[str, str]]:
    fontes, vistos = [], set()
    for hit in hits:
        if hit.note_path in vistos:
            continue
        vistos.add(hit.note_path)
        fontes.append({"title": hit.note_title, "path": hit.note_path,
                       "url": obsidian_url(vault_folder, hit.note_path)})
    return fontes


def ask(question: str, vault: str, vault_folder: str, store, ai, *,
        top_k: int, min_similarity: float, max_link_chunks: int) -> AskResult:
    pergunta = question.strip()
    if not pergunta:
        raise ValueError("A pergunta está vazia.")

    vetor = ai.embed_query(pergunta)
    hits = [h for h in store.search(vault, vetor, k=top_k) if h.similarity >= min_similarity]
    if not hits:
        return AskResult(NO_ANSWER, [], [])

    caminhos = list(dict.fromkeys(h.note_path for h in hits))
    for caminho in store.linked_paths(vault, caminhos)[:max_link_chunks]:
        for vindo in store.search(vault, vetor, k=1, note_paths=[caminho]):
            vindo.via_link = True
            hits.append(vindo)

    resposta = ai.answer(pergunta, hits)
    fontes = [] if resposta.strip().startswith(NO_ANSWER) else _fontes(hits, vault_folder)
    return AskResult(resposta, fontes, hits)
