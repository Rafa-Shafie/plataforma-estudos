# 0012 — Estados do conceito e zoom automático

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (zoom e estados) e seção 5.5

## Contexto
Anos de uso geram milhares de conceitos; revisar todos os cards sempre é impossível.

## Decisão
- Estados do conceito: **ativo**, **manutenção** e **dormente**, trocados automaticamente. O Rafael pode corrigir. O que é pré-requisito do que se estuda agora fica ativo; o resto desce; o **aquecimento** reativa o dormente na hora certa.
- **Zoom automático** na revisão: conceito ativo revisa cards finos; em manutenção, uma pergunta integradora por área; errou, desce para os finos.
- O estado é um invariante do agregado `Conceito` (Conhecimento), com eventos `ConceitoMudouDeEstado` e `ConceitoReativado`. Prática e Avaliação reagem aos eventos.
- Antes de os conceitos descerem para manutenção no fim do período, o domínio é atualizado com os gabaritos de AV e AVS (briefing 5.6).

## Consequências
- O critério exato de troca entre estados é regra de negócio, definida pelo Rafael na F3, não neste ADR.
- A troca automática precisa de relógio injetado e ser determinística para ser testável.
