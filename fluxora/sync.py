from pathlib import Path

from fluxora.chunking import split_note
from fluxora.models import Note, SyncReport
from fluxora.vault import NoteError, list_note_paths, read_note


def plan_changes(disk: dict[str, str], db: dict[str, str]) -> tuple[list[str], list[str], list[str]]:
    novas = sorted(path for path in disk if path not in db)
    alteradas = sorted(path for path in disk if path in db and db[path] != disk[path])
    removidas = sorted(path for path in db if path not in disk)
    return novas, alteradas, removidas


def _texto_do_trecho(chunk) -> str:
    return f"{chunk.heading}\n\n{chunk.text}" if chunk.heading else chunk.text


def _indexar(name: str, nota: Note, store, ai, max_chars: int) -> None:
    trechos = split_note(nota.body, max_chars)
    vetores = ai.embed_documents(nota.title, [_texto_do_trecho(c) for c in trechos]) if trechos else []
    store.upsert_note(name, nota, trechos, vetores)


def sync_vault(name: str, root: Path, store, ai, max_chars: int = 1500) -> SyncReport:
    relatorio = SyncReport(vault=name)
    try:
        caminhos = list_note_paths(root)
    except FileNotFoundError:
        relatorio.errors = 1
        relatorio.error_details.append({"path": "", "erro": f"pasta do cofre não encontrada: {root}"})
        store.record_sync(relatorio)
        return relatorio

    notas: dict[str, Note] = {}
    for caminho in caminhos:
        try:
            nota = read_note(root, caminho)
        except NoteError as erro:
            relatorio.errors += 1
            relatorio.error_details.append({"path": caminho, "erro": str(erro)})
            continue
        if nota.private:
            relatorio.skipped += 1
            continue
        notas[caminho] = nota

    disco = {caminho: nota.content_hash for caminho, nota in notas.items()}
    no_banco = store.note_hashes(name)
    novas, alteradas, removidas = plan_changes(disco, no_banco)

    for caminho in novas + alteradas:
        try:
            _indexar(name, notas[caminho], store, ai, max_chars)
        except Exception as erro:
            relatorio.errors += 1
            relatorio.error_details.append({"path": caminho, "erro": str(erro)})
            continue
        if caminho in novas:
            relatorio.created += 1
        else:
            relatorio.updated += 1

    for caminho in removidas:
        store.delete_note(name, caminho)
    relatorio.removed = len(removidas)
    relatorio.unchanged = sum(1 for caminho, h in disco.items() if no_banco.get(caminho) == h)

    store.record_sync(relatorio)
    return relatorio
