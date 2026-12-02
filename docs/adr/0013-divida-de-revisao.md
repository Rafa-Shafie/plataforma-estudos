# 0013 — Dívida de revisão: aquecimento, trava leve, orçamento e metas

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (dívida de revisão e plano da semana), seção 5.5 e seção 7 (item 9)

## Contexto
Em anos de uso, uma fila infinita de revisões faz o hábito morrer.

## Decisão
- **Aquecimento** antes de estudar um assunto: 3 a 5 minutos de recuperação dos pré-requisitos no grafo.
- **Trava leve:** pré-requisito fraco gera aviso e sugestão de reforço; **nunca bloqueia**.
- **Orçamento diário** fixo: a plataforma escolhe as revisões de maior valor (perto de esquecer × importância no grafo) e só libera cards novos se a carga prevista couber.
- **Meta de retenção por importância:** central ~90%, periférico ~80%. Valores iniciais a calibrar com uso (briefing, seção 12, item 5).
- **Plano da semana** calculado por algoritmo, sem LLM (ADR 0008); o assistente só lança na agenda se o Rafael quiser. Não haverá planejador de rotina adiantado.

## Consequências
- Seleção de revisões, carga prevista e plano são código determinístico no núcleo (Prática), testado com Hypothesis onde houver propriedade.
- Orçamento e metas são configuração do Rafael, não constantes no código.
