---
tags: [ia, vetores, bancos]
---
# Banco de Dados Vetorial

Banco capaz de armazenar [[Embeddings]] e buscar os vetores mais próximos de uma consulta.

## Exemplos
PostgreSQL com a extensão **pgvector**, ChromaDB e outros.

## Busca exata e aproximada
A busca exata compara a consulta com todos os vetores. A busca aproximada usa [[Índices]] como o HNSW, trocando um pouco de precisão por velocidade.

## pgvector
O operador `<=>` calcula a distância de cosseno. A similaridade é 1 menos essa distância.
