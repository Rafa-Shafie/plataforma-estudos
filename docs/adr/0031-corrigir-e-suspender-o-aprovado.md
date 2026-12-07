# 0031 — Corrigir e suspender o que já foi aprovado

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 1 (ponto 4); a ADR 0019 deixou em aberto

## Contexto
Um erro de digitação ou uma resposta imprecisa não podem exigir recriar o card, e nada aprovado é apagado (ADR 0011). Hoje só se edita o que ainda é proposta (ADR 0024 e ADR 0025).

## Decisão (implementação na F2)
- O Rafael corrige conceito e card aprovados, **só na PWA**. A versão anterior fica guardada.
- Corrigir **mantém a agenda** do FSRS. A opção "tratar como novo" zera a agenda; o card volta a contar no limite de cards novos, e o histórico de revisões permanece.
- **Suspender** é uma situação do card (`suspenso`): sai da revisão, não é apagado e pode voltar. Suspender um conceito é suspender os cards dele; o conceito não ganha situação nova.
- Quando implementada, substitui a regra "editar só enquanto proposto" das ADRs 0024 e 0025.

## Consequências
- Migração: versões e a situação nova do card.
- A otimização do FSRS (F6) precisa enxergar o "tratar como novo".
