from pathlib import Path

import pytest

from fluxora.config import ConfigError, load_settings, parse_vaults

BASE = {
    "GEMINI_API_KEY": "k",
    "DATABASE_URL": "postgresql://x",
    "SYNC_SECRET": "s" * 16,
    "FLUXORA_VAULTS": "empresa=vaults/empresa;estudos=vaults/estudos",
}


def test_parse_vaults_relativo_ao_projeto(tmp_path):
    assert parse_vaults("empresa=vaults/empresa;estudos=vaults/estudos", tmp_path) == {
        "empresa": tmp_path / "vaults/empresa",
        "estudos": tmp_path / "vaults/estudos",
    }


def test_parse_vaults_caminho_absoluto_fica_igual(tmp_path):
    assert parse_vaults(f"x={tmp_path}", Path("C:/outro")) == {"x": tmp_path}


def test_parse_vaults_nome_invalido():
    with pytest.raises(ConfigError):
        parse_vaults("Empresa X=vaults/empresa", Path("."))


def test_falta_variavel_obrigatoria():
    env = dict(BASE)
    del env["GEMINI_API_KEY"]
    with pytest.raises(ConfigError, match="GEMINI_API_KEY"):
        load_settings(env)


def test_segredo_curto():
    with pytest.raises(ConfigError, match="SYNC_SECRET"):
        load_settings({**BASE, "SYNC_SECRET": "curto"})


def test_padroes():
    s = load_settings(BASE)
    assert (s.embed_model, s.chat_model, s.embed_dim, s.top_k, s.min_similarity) == (
        "gemini-embedding-2",
        "gemini-3.5-flash-lite",
        768,
        5,
        0.65,
    )


def test_sobrescreve_limite():
    assert load_settings({**BASE, "FLUXORA_MIN_SIMILARITY": "0.6"}).min_similarity == 0.6
