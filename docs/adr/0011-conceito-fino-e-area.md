# 0011 — Conceito fino agrupado em área; nó fino nunca é apagado

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (granularidade)

## Contexto
Conceitos finos (ex.: "rotação em AVL") dão precisão para medir e revisar, mas o Rafael quer ver o panorama ("Árvores").

## Decisão
- A unidade de medida é o **conceito fino**. Conceitos são agrupados em **áreas**; as métricas ficam no fino e a exibição soma por área.
- **Nós finos nunca são apagados.** Conceito errado ou duplicado é mesclado, renomeado ou marcado, mantendo o histórico de tentativas.
- Conceitos novos entram por proposta aprovada pelo Rafael (Ingestão), nunca direto pela IA.

## Consequências
- O histórico de uma vida de estudo permanece íntegro; o grafo só cresce.
- Mesclar duplicatas (deduplicação, F5) exige um mecanismo de "conceito substituído por" em vez de exclusão.
- Agregação por área precisa ser definida com cuidado para não esconder fraqueza de um conceito fino.
