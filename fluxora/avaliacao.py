from collections.abc import Callable

from fluxora.models import SearchHit


def avaliar(casos: list[dict], buscar: Callable[[str, str], list[SearchHit]], limite: float) -> list[dict]:
    resultados = []
    for caso in casos:
        achados = buscar(caso["cofre"], caso["pergunta"])
        acima = {h.note_path for h in achados if h.similarity >= limite}
        esperada = caso["esperada"]
        ok = esperada in acima if esperada else not acima
        resultados.append({
            "pergunta": caso["pergunta"],
            "esperada": esperada,
            "top1": achados[0].note_path if achados else None,
            "sim_top1": achados[0].similarity if achados else 0.0,
            "ok": ok,
        })
    return resultados
