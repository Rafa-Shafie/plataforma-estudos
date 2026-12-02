# 0006 — Postgres como verdade, Neo4j como projeção via outbox

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (bancos) e seção 7 (item 4)

## Contexto
Quer-se aprender Neo4j e usar Cypher para gargalos e visualização sem arriscar dado de uma vida. O plano grátis do AuraDB pausa e não tem backup.

## Decisão
- **Postgres (Neon) + pgvector** é a fonte da verdade de cards, tentativas e grafo.
- **Neo4j é projeção de leitura, reconstruível**, alimentada por **outbox**: o evento é gravado na mesma transação do dado e um consumidor atualiza o grafo. Nada escreve no Neo4j fora desse consumidor.
- A revisão de cards depende só do Postgres. Com o Neo4j pausado ou fora, as funções de grafo mostram "indisponível".
- Neo4j só entra em adaptadores de saída de Conhecimento e Avaliação (import-linter, ADR 0004).

## Consequências
- Sem dupla escrita e sem divergência permanente: se divergir, reconstrói-se do Postgres.
- Consistência eventual: o grafo pode atrasar segundos ou ficar indisponível.
- Backup só do Postgres (R2); Neo4j não precisa.

## Alternativas descartadas
Neo4j como fonte da verdade.
