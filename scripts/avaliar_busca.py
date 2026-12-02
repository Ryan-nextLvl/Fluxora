import argparse
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fluxora.ai import GeminiClient  # noqa: E402
from fluxora.avaliacao import avaliar  # noqa: E402
from fluxora.config import load_settings  # noqa: E402
from fluxora.store import PgStore  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Confere se a busca vetorial acha a nota esperada.")
    parser.add_argument("--limite", type=float, help="similaridade mínima (padrão: a do .env)")
    args = parser.parse_args()

    settings = load_settings()
    limite = args.limite if args.limite is not None else settings.min_similarity
    ai = GeminiClient(settings.gemini_api_key, settings.embed_model, settings.chat_model, settings.embed_dim)
    store = PgStore(settings.database_url)
    casos = yaml.safe_load((RAIZ / "eval" / "perguntas.yaml").read_text(encoding="utf-8"))

    def buscar(cofre, pergunta):
        return store.search(cofre, ai.embed_query(pergunta), k=settings.top_k)

    resultados = avaliar(casos, buscar, limite)
    store.close()
    for r in resultados:
        estado = "OK    " if r["ok"] else "FALHOU"
        print(f"{estado} {r['sim_top1']:.2f} {r['top1']}  <- {r['pergunta']}")
    print(f"limite {limite:.2f}: {sum(r['ok'] for r in resultados)}/{len(resultados)} ok")
    return 0 if all(r["ok"] for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
