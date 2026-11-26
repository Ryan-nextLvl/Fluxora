---
tags: [fundamentos, modelagem]
---
# Normalização

Processo de organizar tabelas para reduzir redundância e evitar anomalias de inserção, atualização e exclusão.

- **1FN:** cada campo guarda um valor atômico, sem grupos repetidos.
- **2FN:** está na 1FN e nenhum atributo não chave depende de apenas parte de uma chave composta.
- **3FN:** está na 2FN e nenhum atributo não chave depende de outro atributo não chave.

Normalizar demais pode exigir muitos JOINs. Às vezes se desnormaliza de propósito para ganhar leitura. Veja [[Modelo Relacional]] e [[Índices]].
