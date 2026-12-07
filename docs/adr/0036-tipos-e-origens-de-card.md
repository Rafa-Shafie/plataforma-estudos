# 0036 — Tipos e origens de card entram quando forem usados

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 2 (itens 4 e 5); ADR 0019; decisões do Rafael ao aprovar o plano de 2026-12-07

## Contexto
O adendo lista tipos e origens futuros e sugere que o enum já os preveja. A ADR 0019 diz que tipo vazio não entra. O banco guarda tipo e origem como texto, então acrescentar depois não exige migração.

## Decisão
- Mantida a ADR 0019: cada tipo ou origem entra junto com o código que o usa.
- Previstos:
  - tipos: `multipla_escolha` e `termo` (F2); `trade_off`, `explicacao` e `ponte` (F4);
  - origens: `importacao`, `fixacao`, `lista`, `simulado`, `tutor`, `artigo` e `projeto`.
- **Origem nova agora: `assistente`**, para card que a IA propõe fora de um despejo. `manual` quer dizer que o Rafael escreveu.
- **Múltipla escolha só com questões escritas pelo Rafael ou pela IA**, nunca copiadas de lista, simulado ou prova. De listas e simulados guardam-se conceito, acerto, tipo de erro e confiança.

## Consequências
- O card `ponte` liga dois conceitos, e o modelo atual tem um só: decidir na F4.
