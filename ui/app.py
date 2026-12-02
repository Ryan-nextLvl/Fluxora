import html
import os
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(page_title="Fluxora", page_icon="🧠", layout="centered")
st.title("Fluxora")
st.caption("Pergunte às suas notas do Obsidian. A resposta usa só o que for encontrado nelas.")


def buscar_status() -> list[dict]:
    try:
        resposta = requests.get(f"{API_URL}/status", timeout=5)
        resposta.raise_for_status()
        return resposta.json()["vaults"]
    except requests.RequestException:
        st.error(f"Não consegui falar com a API do Fluxora em {API_URL}. Ela está rodando?")
        st.stop()


def descrever_sync(sync: dict | None) -> str:
    if not sync:
        return "Última sincronização: ainda não houve"
    hora = datetime.fromisoformat(sync["finished_at"]).astimezone().strftime("%d/%m %H:%M")
    return (f"Última sincronização: {hora}\n\n"
            f"(+{sync['created']} / ~{sync['updated']} / −{sync['removed']}, erros {sync['errors']})")


def mostrar_resposta(mensagem: dict) -> None:
    st.markdown(mensagem["answer"])
    fontes = mensagem.get("sources", [])
    if fontes:
        links = " · ".join(f'<a href="{html.escape(f["url"], quote=True)}">{html.escape(f["title"])}</a>' for f in fontes)
        st.markdown(f"Fontes (abrem no Obsidian): {links}", unsafe_allow_html=True)
    trechos = mensagem.get("chunks", [])
    if trechos:
        with st.expander("Trechos recuperados (busca vetorial)"):
            for trecho in trechos:
                secao = f" › {trecho['heading']}" if trecho["heading"] else ""
                origem = " (link)" if trecho["via_link"] else ""
                coluna_texto, coluna_numero = st.columns([4, 1])
                coluna_texto.markdown(f"**{trecho['note_title']}**{secao}{origem}")
                coluna_numero.markdown(f"`{trecho['similarity']:.2f}`".replace(".", ","))
                st.progress(min(max(trecho["similarity"], 0.0), 1.0))
                st.caption(trecho["content"])


cofres = buscar_status()
with st.sidebar:
    nome = st.selectbox("Cofre", [c["name"] for c in cofres])
    atual = next(c for c in cofres if c["name"] == nome)
    esquerda, direita = st.columns(2)
    esquerda.metric("Notas", atual["notes"])
    direita.metric("Trechos", atual["chunks"])
    st.caption(descrever_sync(atual["last_sync"]))

EXEMPLOS = {
    "empresa": [
        "Abri a caixa e não curti. Ainda dá pra mandar de volta?",
        "Quanto tempo de garantia tem a Cafeteira Brisa?",
        "A partir de que valor o frete é grátis?",
        "Vocês atendem aos sábados?",
    ],
    "estudos": [
        "Para que serve um índice em um banco de dados?",
        "Quais são os passos do RAG?",
        "O que significa atomicidade?",
    ],
}
with st.sidebar:
    if EXEMPLOS.get(nome):
        st.markdown("**Perguntas de exemplo**")
        for exemplo in EXEMPLOS[nome]:
            if st.button(exemplo, key=f"exemplo-{nome}-{exemplo}", use_container_width=True):
                st.session_state["pergunta_pendente"] = exemplo

historico = st.session_state.setdefault("historico", {}).setdefault(nome, [])
for mensagem in historico:
    with st.chat_message(mensagem["role"]):
        if mensagem["role"] == "user":
            st.markdown(mensagem["text"])
        else:
            mostrar_resposta(mensagem)

pergunta = st.chat_input("Pergunte algo às notas…") or st.session_state.pop("pergunta_pendente", None)
if pergunta:
    historico.append({"role": "user", "text": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Buscando nas notas…"):
                resposta = requests.post(f"{API_URL}/ask", json={"vault": nome, "question": pergunta}, timeout=90)
        except requests.RequestException:
            st.error(f"Não consegui falar com a API do Fluxora em {API_URL}. Ela está rodando?")
            st.stop()
        if resposta.status_code == 200:
            dados = resposta.json()
            mensagem = {"role": "assistant", **dados}
            historico.append(mensagem)
            mostrar_resposta(mensagem)
            if dados["answer"].startswith("Não encontrei"):
                st.info(f"A Fluxora só responde com o que está escrito nas notas do cofre «{nome}». "
                        "Reformule a pergunta, confira se escolheu o cofre certo ou use um dos exemplos da barra lateral.")
        elif resposta.status_code == 503:
            st.warning(resposta.json().get("detail", "Serviço indisponível. Tente de novo em instantes."))
        else:
            st.error(f"A API recusou o pedido ({resposta.status_code}).")
