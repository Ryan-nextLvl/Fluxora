---
tags: [ia, vetores]
---
# Embeddings

Um embedding é um vetor de números que representa o significado de um texto. Textos com sentidos parecidos geram vetores próximos, mesmo usando palavras diferentes.

## Similaridade de cosseno
Mede o ângulo entre dois vetores. Quanto mais perto de 1, mais parecidos.

## Trechos
Documentos longos são divididos em trechos (chunks) antes de gerar os embeddings, para que a busca recupere só a parte relevante.

Os vetores são guardados em um [[Banco de Dados Vetorial]] e usados no [[RAG]].
