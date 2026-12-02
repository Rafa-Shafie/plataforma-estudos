# 0009 — Métrica de recuperação; tempo estudado não é métrica

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (princípio 1 e "o que medir") e seção 7 (item 8)

## Contexto
Releitura e "horas estudadas" dão sensação de progresso sem resultado. Testar-se e espaçar são as técnicas de maior utilidade na literatura. Otimizar o que se mede pode distorcer o que se quer (Goodhart).

## Decisão
- Mede-se **desempenho em recuperação**: acertos, retenção, domínio por conceito e calibração (confiança antes de revelar a resposta, Brier score por área).
- **Tempo estudado não é métrica**: não é registrado como medida de progresso, não entra em relatório como indicador nem em meta.
- Cada técnica é o jeito normal de usar a plataforma; cada momento tem um "por que isso?" opcional e os relatórios mostram o efeito com os dados do Rafael.
- Com poucos dados, a métrica mostra "dados insuficientes" em vez de um número enganoso.

## Consequências
- O modelo de dados não precisa de cronômetro. Se um dia algum tempo for registrado (ex.: latência de resposta para o FSRS), é dado do algoritmo, não métrica de estudo.
