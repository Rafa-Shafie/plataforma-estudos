# 0032 — Prévia do intervalo e desfazer a última resposta

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 1 (ponto 5); a ADR 0024 deixou fora da F1

## Contexto
A prévia ensina o espaçamento e o desfazer corrige um toque errado. Mas o histórico de revisões é permanente (ADR 0022) e cada resposta publica um evento.

## Decisão (implementação na F2)
- Os botões mostram o intervalo que cada nota daria. Quem calcula é o agendador, sem gravar nada.
- **Desfazer vale só para a última resposta da sessão.** A revisão é marcada como **anulada** (não é apagada), a agenda anterior volta e sai o evento `RevisaoDesfeita`.
- Cada revisão passa a guardar a agenda que existia antes dela.
- Revisão anulada não conta no limite de cards novos nem em métrica.

## Consequências
- Migração em `pratica.revisao`.
- A Avaliação precisa tratar o evento de anulação.
