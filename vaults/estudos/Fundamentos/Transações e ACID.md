---
tags: [fundamentos, transacoes]
---
# Transações e ACID

Uma transação é um conjunto de operações tratado como uma única unidade.

- **Atomicidade:** tudo é aplicado ou nada é.
- **Consistência:** o banco passa de um estado válido para outro.
- **Isolamento:** transações simultâneas não interferem de forma indevida.
- **Durabilidade:** depois do COMMIT, os dados permanecem mesmo com falha.

Exemplo: numa transferência, o débito e o crédito precisam acontecer juntos. Se algo falhar, usa-se ROLLBACK.
