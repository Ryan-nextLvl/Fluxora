---
tags: [ia, rag]
---
# RAG

RAG significa Retrieval-Augmented Generation, ou geração aumentada por recuperação.

## Passos
1. A pergunta vira um embedding.
2. O [[Banco de Dados Vetorial]] devolve os trechos mais parecidos.
3. Os trechos entram no prompt como contexto.
4. O modelo responde com base neles e cita as fontes.

## Por que usar
O modelo passa a responder sobre dados que não conhecia, com menos chance de inventar. A qualidade depende de recuperar os trechos certos.
