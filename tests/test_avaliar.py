from fluxora.avaliacao import avaliar
from fluxora.models import SearchHit


def test_avaliar():
    hits = {"p1": [SearchHit("a.md", "A", None, "x", 0.7)], "p2": [SearchHit("b.md", "B", None, "y", 0.4)]}
    casos = [{"cofre": "c", "pergunta": "p1", "esperada": "a.md"}, {"cofre": "c", "pergunta": "p2", "esperada": None}]
    r = avaliar(casos, lambda cofre, p: hits[p], limite=0.5)
    assert [x["ok"] for x in r] == [True, True] and r[0]["sim_top1"] == 0.7
