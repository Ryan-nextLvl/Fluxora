---
tags: [desempenho]
---
# Índices

Um índice é uma estrutura auxiliar que permite localizar linhas sem percorrer a tabela inteira.

## Para que serve
Acelera consultas que filtram, ordenam ou fazem JOIN pelas colunas indexadas.

## Custo
Ocupa espaço e torna INSERT, UPDATE e DELETE mais lentos, porque o índice também precisa ser atualizado.

## Tipos comuns
- **B-tree:** o padrão no PostgreSQL; bom para igualdade e intervalos.
- **Hash:** apenas igualdade.
- **HNSW e IVFFlat:** índices do pgvector para busca aproximada de vetores. Veja [[Banco de Dados Vetorial]].
