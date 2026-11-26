import hashlib
import os
import re
from pathlib import Path, PurePosixPath

import yaml

from fluxora.models import Note

LINK = re.compile(r"(!?)\[\[([^\]]+)\]\]")
ANEXOS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp", ".pdf",
    ".mp3", ".mp4", ".wav", ".ogg", ".m4a", ".webm", ".mov", ".mkv", ".canvas", ".base",
}


class NoteError(Exception):
    pass


def list_note_paths(root: Path) -> list[str]:
    if not root.is_dir():
        raise FileNotFoundError(root)
    caminhos = []
    for pasta, subpastas, arquivos in os.walk(root, followlinks=False):
        atual = Path(pasta)
        subpastas[:] = [
            nome for nome in subpastas
            if not nome.startswith(".") and not _e_atalho(atual / nome)
        ]
        for nome in arquivos:
            arquivo = atual / nome
            if nome.lower().endswith(".md") and not _e_atalho(arquivo):
                caminhos.append(arquivo.relative_to(root).as_posix())
    return sorted(caminhos)


def _e_atalho(caminho: Path) -> bool:
    return caminho.is_symlink() or os.path.isjunction(caminho)


def read_note(root: Path, rel_path: str) -> Note:
    arquivo = root / rel_path
    if not arquivo.resolve().is_relative_to(root.resolve()):
        raise NoteError("caminho fora do cofre")
    try:
        dados = arquivo.read_bytes()
    except OSError as erro:
        raise NoteError(f"não foi possível ler o arquivo: {erro}") from erro
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        raise NoteError("arquivo não está em UTF-8") from erro

    frontmatter, corpo = parse_frontmatter(texto.replace("\r\n", "\n"))
    return Note(
        path=rel_path,
        title=PurePosixPath(rel_path).stem,
        body=corpo,
        private=frontmatter.get("privado") is True,
        links=extract_links(corpo),
        content_hash=hashlib.sha256(dados).hexdigest(),
    )


def parse_frontmatter(text: str) -> tuple[dict, str]:
    linhas = text.split("\n")
    if linhas[0] != "---":
        return {}, text
    for i in range(1, len(linhas)):
        if linhas[i].strip() == "---":
            try:
                dados = yaml.safe_load("\n".join(linhas[1:i]))
            except yaml.YAMLError as erro:
                raise NoteError("frontmatter inválido") from erro
            if dados is None:
                dados = {}
            if not isinstance(dados, dict):
                raise NoteError("frontmatter inválido")
            return dados, "\n".join(linhas[i + 1:]).lstrip("\n")
    return {}, text


def extract_links(body: str) -> list[str]:
    alvos = []
    for exclamacao, conteudo in LINK.findall(body):
        if exclamacao:
            continue
        alvo = conteudo.split("|")[0].split("#")[0].strip().split("/")[-1]
        sufixo = PurePosixPath(alvo).suffix.lower()
        if sufixo == ".md":
            alvo = alvo[:-3]
        elif sufixo in ANEXOS:
            continue
        if alvo and alvo not in alvos:
            alvos.append(alvo)
    return alvos
