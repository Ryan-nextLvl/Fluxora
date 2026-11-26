import re

from fluxora.models import Chunk

TITULO = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
CERCA = ("```", "~~~")


def split_note(body: str, max_chars: int = 1500) -> list[Chunk]:
    secoes = []
    pilha: list[tuple[int, str]] = []
    titulo_atual = None
    linhas: list[str] = []
    em_codigo = False

    for linha in body.split("\n"):
        if linha.lstrip().startswith(CERCA):
            em_codigo = not em_codigo
        titulo = None if em_codigo else TITULO.match(linha)
        if titulo:
            secoes.append((titulo_atual, linhas))
            nivel = len(titulo.group(1))
            pilha = [(n, t) for n, t in pilha if n < nivel] + [(nivel, titulo.group(2))]
            titulo_atual = " > ".join(t for _, t in pilha)
            linhas = []
        else:
            linhas.append(linha)
    secoes.append((titulo_atual, linhas))

    trechos = []
    for titulo, linhas in secoes:
        texto = "\n".join(linhas).strip()
        if texto:
            for parte in _dividir(texto, max_chars):
                trechos.append(Chunk(len(trechos), titulo, parte))
    return trechos


def _dividir(texto: str, max_chars: int) -> list[str]:
    if len(texto) <= max_chars:
        return [texto]
    partes = []
    atual = ""
    for paragrafo in re.split(r"\n\s*\n", texto):
        paragrafo = paragrafo.strip()
        while len(paragrafo) > max_chars:
            if atual:
                partes.append(atual)
                atual = ""
            partes.append(paragrafo[:max_chars])
            paragrafo = paragrafo[max_chars:]
        if not paragrafo:
            continue
        if atual and len(atual) + 2 + len(paragrafo) > max_chars:
            partes.append(atual)
            atual = paragrafo
        else:
            atual = f"{atual}\n\n{paragrafo}" if atual else paragrafo
    if atual:
        partes.append(atual)
    return partes
