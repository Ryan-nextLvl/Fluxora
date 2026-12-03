# Fluxora

Um "cérebro" para cofres do Obsidian: você pergunta em linguagem natural e a Fluxora responde usando **somente o que está nas suas notas**, mostrando de quais notas tirou a resposta e quão parecido cada trecho era com a pergunta.

Projeto de portfólio, feito a partir do trabalho de composição de Projeto de Banco de Dados (Banco de Dados Vetorial + RAG).

## Links do trabalho

- **Vídeo demonstrativo (YouTube):** https://youtu.be/dbciLcLi_yM
- **Código (GitHub):** https://github.com/Ryan-nextLvl/Fluxora

## Como funciona

```mermaid
flowchart LR
    V[Cofre do Obsidian\n.md] -->|lê e divide em trechos| API[API FastAPI]
    API -->|embeddings| G[Gemini]
    API -->|vetores + notas| S[(Supabase\nPostgreSQL + pgvector)]
    N8N[n8n] -->|POST /sync a cada minuto| API
    N8N -->|aviso se falhar| T[Telegram]
    UI[Interface Streamlit] -->|POST /ask| API
    API -->|busca por similaridade| S
    API -->|trechos + pergunta| G
```

**Sincronização:** o n8n chama `POST /sync` a cada minuto. A API compara o hash de cada nota com o do banco e só reindexa o que mudou. Cada nota é dividida por títulos, cada trecho vira um vetor de 768 dimensões e é gravado no pgvector. Notas apagadas saem do banco; notas com `privado: true` nunca entram.

**Pergunta (RAG):** a pergunta vira um vetor, o banco devolve os trechos mais parecidos (similaridade de cosseno), os abaixo do limite são descartados e os restantes são entregues ao Gemini como contexto. As notas ligadas por `[[links]]` aos melhores trechos também podem entrar. Se nada passar do limite, a resposta é "Não encontrei isso nas notas." e a IA nem é chamada.

## Requisitos do trabalho e onde estão

| Requisito | Onde |
|---|---|
| Banco de dados vetorial | `db/schema.sql` e `fluxora/store.py` (PostgreSQL com pgvector, índice HNSW) |
| Geração de embeddings | `fluxora/ai.py` (`GeminiClient.embed_documents` e `embed_query`) |
| Recuperação por similaridade | `PgStore.search` em `fluxora/store.py` |
| RAG | `fluxora/ask.py` |
| Interface | `ui/app.py` (Streamlit) |
| n8n | `n8n/fluxora-sync.json` |

## Tecnologias

Python 3.12, FastAPI, Streamlit, Supabase (PostgreSQL + pgvector), Gemini (embeddings e respostas), n8n, Telegram (avisos), pytest.

## Cofres de demonstração

- `vaults/empresa`: Aurora Casa, uma loja online **fictícia** (políticas, produtos e atendimento). Tem uma nota marcada como privada, usada para mostrar que ela não é indexada.
- `vaults/estudos`: notas de estudo de Banco de Dados.

Todo o conteúdo é inventado para o projeto. O cofre pessoal de quem usa a Fluxora nunca deve ser colocado neste repositório.

## Como executar

Pré-requisitos: Windows com PowerShell, Python 3.12, Node.js (para o n8n).

1. **Ambiente Python**

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

2. **Banco no Supabase.** Crie um projeto, abra o *SQL Editor* e rode o conteúdo de `db/schema.sql`.
3. **Chave do Gemini.** Gere em https://aistudio.google.com/apikey.
4. **Configuração.** Copie `.env.example` para `.env` e preencha:
   - `GEMINI_API_KEY`: a chave do passo 3;
   - `DATABASE_URL`: a string do **Session pooler** do Supabase (porta 5432), com a senha codificada para URL;
   - `SYNC_SECRET`: um texto aleatório de pelo menos 16 caracteres;
   - `FLUXORA_VAULTS`: `nome=pasta` separados por `;` (já vem com os dois cofres de demonstração).
5. **n8n** (opcional, faz a sincronização automática):

   ```powershell
   npm install -g n8n
   scripts\iniciar-n8n.cmd
   ```

   Em `http://localhost:5678/setup`, crie a conta de dono e importe `n8n/fluxora-sync.json` (*Workflows → Import from file*). Depois:
   - crie a credencial **Fluxora sync**, do tipo *Header Auth*, com nome `X-Sync-Secret` e o valor de `SYNC_SECRET`;
   - crie um bot no @BotFather, mande uma mensagem a ele e crie a credencial **Fluxora bot**, do tipo *Telegram API*, com o token;
   - nos três nós do Telegram, troque `SEU_CHAT_ID` pelo seu chat id (aparece em `https://api.telegram.org/bot<TOKEN>/getUpdates` depois de você escrever ao bot);
   - ative o workflow. A API precisa estar rodando antes disso, senão o n8n avisa que ela não respondeu.

   O workflow chama `/sync` a cada minuto e avisa no Telegram se a API estiver fora do ar, se ela responder com erro ou se alguma nota falhar ao ser indexada.
6. **Subir a API e a interface**, cada uma em um terminal:

   ```powershell
   scripts\iniciar-api.cmd
   scripts\iniciar-interface.cmd
   ```

   A interface fica em `http://127.0.0.1:8501`. Faça a primeira sincronização pelo n8n ("Sincronizar agora") ou com:

   ```powershell
   curl.exe -X POST http://127.0.0.1:8000/sync -H "X-Sync-Secret: SEU_SEGREDO"
   ```

   A API, a interface e o n8n escutam apenas em `127.0.0.1`.

Projetos gratuitos do Supabase são pausados quando ficam parados. Se isso acontecer, reative-o no painel.

Para abrir as fontes direto no Obsidian, abra `vaults/empresa` e `vaults/estudos` uma vez com "Abrir pasta como cofre".

## Testes

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m pytest -m integration
```

O primeiro roda sem rede, com IA e banco simulados. O segundo usa o Supabase e o Gemini reais e precisa do `.env` preenchido.

## Privacidade

Os trechos indexados são enviados ao Gemini (embeddings e respostas) e guardados no Supabase. No plano gratuito, o Google pode usar os dados enviados para melhorar seus produtos. Por isso, use a Fluxora apenas com cofres sem informações sensíveis e marque com `privado: true` no cabeçalho da nota o que não deve ser indexado.
