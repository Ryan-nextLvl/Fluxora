from fluxora.chunking import split_note
from fluxora.models import Chunk


def test_sem_titulos():
    assert split_note("Texto simples.") == [Chunk(0, None, "Texto simples.")]


def test_caminho_de_titulos():
    c = split_note("Intro\n# A\ntexto a\n## B\ntexto b\n# C\ntexto c")
    assert [(x.idx, x.heading, x.text) for x in c] == [
        (0, None, "Intro"),
        (1, "A", "texto a"),
        (2, "A > B", "texto b"),
        (3, "C", "texto c"),
    ]


def test_titulo_em_bloco_de_codigo_nao_divide():
    c = split_note("# A\n```\n# não é título\n```")
    assert len(c) == 1 and c[0].heading == "A" and "# não é título" in c[0].text


def test_secoes_vazias_somem():
    assert [x.heading for x in split_note("# Garantia\n\n## Prazos\n12 meses")] == ["Garantia > Prazos"]


def test_secao_longa_quebra_por_paragrafo():
    corpo = "# A\n" + "\n\n".join(["p" * 400] * 5)
    c = split_note(corpo, max_chars=1000)
    assert len(c) == 3 and all(len(x.text) <= 1000 and x.heading == "A" for x in c)


def test_paragrafo_gigante_corta_no_limite():
    assert [len(x.text) for x in split_note("x" * 2500, max_chars=1000)] == [1000, 1000, 500]
