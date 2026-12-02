# 0015 — Previsão de nota em faixa, validada contra a nota real

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (previsão da nota, v1.1) e seção 5.6

## Contexto
Com 10 questões de 0,8, a nota oscila cerca de ±1,2 ponto mesmo com domínio fixo, e o chute acerta 20–25% por questão. Uma prova isolada não prova nada.

## Decisão
- A previsão é **sempre uma faixa** ("entre 5,6 e 7,2"), nunca um número. O tipo que a representa não admite valor único.
- **Previsão × nota real** de cada prova ficam registradas, com diagnóstico de erro sistemático.
- **Recalibração** depois de 4 a 6 provas, atrás da porta `PrevisorDeNota` (F6). O simulado ganha peso na prontidão se, sozinho, prever a nota melhor que o modelo.
- **Degradação elegante:** se a previsão seguir ruim, deixa de sugerir "a partir de quando" e mostra só a lista do que reforçar.
- A nota **não** atualiza o domínio por conceito (é ruidosa e, sem gabarito, não diz qual conceito errou): é resultado do curso e validação do modelo.
- Previsão calculada por código (ADR 0008).

## Consequências
- Interfaces (PWA e MCP) exibem faixa e incerteza, nunca um ponto.
- É preciso guardar histórico de previsões e notas reais para a recalibração.
