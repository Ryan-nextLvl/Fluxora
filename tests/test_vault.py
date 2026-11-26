import hashlib
import os
from pathlib import Path

import pytest

from fluxora.vault import NoteError, extract_links, list_note_paths, read_note

RAIZ_DO_PROJETO = Path(__file__).resolve().parent.parent


def escrever(root: Path, rel: str, conteudo: str) -> None:
    arquivo = root / rel
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(conteudo, encoding="utf-8", newline="")


def test_le_titulo_corpo_e_hash(tmp_path):
    texto = "---\ntags: [x]\n---\n# Garantia\nQuadro com 5 anos."
    escrever(tmp_path, "Políticas/Garantia.md", texto)
    n = read_note(tmp_path, "Políticas/Garantia.md")
    assert (n.path, n.title, n.private) == ("Políticas/Garantia.md", "Garantia", False)
    assert n.body.startswith("# Garantia") and "tags" not in n.body
    assert n.content_hash == hashlib.sha256(texto.encode()).hexdigest()


def test_privado_true(tmp_path):
    escrever(tmp_path, "a.md", "---\nprivado: true\n---\nsegredo")
    assert read_note(tmp_path, "a.md").private is True


def test_frontmatter_com_crlf(tmp_path):
    (tmp_path / "a.md").write_bytes(b"---\r\nprivado: true\r\n---\r\nx")
    assert read_note(tmp_path, "a.md").private is True


def test_frontmatter_invalido(tmp_path):
    escrever(tmp_path, "a.md", "---\nprivado: [true\n---\nx")
    with pytest.raises(NoteError):
        read_note(tmp_path, "a.md")


def test_nao_utf8(tmp_path):
    (tmp_path / "a.md").write_bytes(b"\xff\xfe\x00abc")
    with pytest.raises(NoteError):
        read_note(tmp_path, "a.md")


def test_caminho_fora_do_cofre(tmp_path):
    (tmp_path / "fora.md").write_text("x", encoding="utf-8")
    cofre = tmp_path / "cofre"
    cofre.mkdir()
    with pytest.raises(NoteError):
        read_note(cofre, "../fora.md")


def test_extrai_links():
    corpo = (
        "Veja [[Garantia]], [[Política de Trocas e Devoluções|política de trocas]], "
        "[[Garantia#Prazos]], [[Busca com IA/RAG]], [[Nota.md]] e ![[foto.png]]"
    )
    assert extract_links(corpo) == ["Garantia", "Política de Trocas e Devoluções", "RAG", "Nota"]


def test_lista_ignora_ocultas_e_nao_md(tmp_path):
    for rel in [".obsidian/x.md", ".trash/y.md", "a.md", "Sub Pasta/b.MD", "c.txt"]:
        escrever(tmp_path, rel, "x")
    assert list_note_paths(tmp_path) == ["Sub Pasta/b.MD", "a.md"]


def test_lista_pula_link_simbolico(tmp_path):
    escrever(tmp_path, "fora/segredo.md", "x")
    cofre = tmp_path / "cofre"
    cofre.mkdir()
    try:
        os.symlink(tmp_path / "fora", cofre / "atalho", target_is_directory=True)
    except OSError:
        pytest.skip("Windows sem permissão para criar link simbólico")
    assert list_note_paths(cofre) == []


def test_cofre_inexistente(tmp_path):
    with pytest.raises(FileNotFoundError):
        list_note_paths(tmp_path / "nao-existe")


def test_le_cofre_de_demonstracao():
    raiz = RAIZ_DO_PROJETO / "vaults/empresa"
    caminhos = list_note_paths(raiz)
    assert "Políticas/Política de Trocas e Devoluções.md" in caminhos
    assert read_note(raiz, "Interno/Margens e Fornecedores.md").private is True
