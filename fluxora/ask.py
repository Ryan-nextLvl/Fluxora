import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import quote

from fluxora.ai import NO_ANSWER
from fluxora.models import SearchHit


@dataclass
class AskResult:
    answer: str
    sources: list[dict[str, str]]
    hits: list[SearchHit]


PEDIDO_DE_LISTA = re.compile(
    r"(?:(?:quero|mostre|mostra|liste|lista|listar|ver|veja|quais(?: sao)?)(?: (?:me|todas|as|suas|minhas|nossas|essas|estas))* notas"
    r"(?: (?:existem|tem|ha|disponiveis|do cofre|deste cofre))*"
    r"|o que (?:tem|ha|existe) (?:neste|nesse|no) cofre)"
)


def _e_pedido_de_lista(pergunta: str) -> bool:
    sem_acento = unicodedata.normalize("NFD", pergunta.lower())
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    limpa = re.sub(r"[?!.,;:]", "", sem_acento).strip()
    return PEDIDO_DE_LISTA.fullmatch(limpa) is not None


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

    if _e_pedido_de_lista(pergunta):
        notas = store.list_notes(vault)
        if not notas:
            return AskResult(NO_ANSWER, [], [])
        fontes = [{"title": titulo, "path": caminho, "url": obsidian_url(vault_folder, caminho)}
                  for caminho, titulo in notas]
        linhas = "\n".join(f"- {titulo}" for _, titulo in notas)
        return AskResult(f"O cofre «{vault_folder}» tem {len(notas)} notas:\n{linhas}", fontes, [])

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
