# 0030 — Card novo em conceito aprovado, pela PWA

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 1 (ponto 3); a ADR 0025 deixou para depois

## Contexto
A API já aceita propor um card para um conceito aprovado, mas a PWA não tem onde fazer isso. Também não há como pedir à API os cards de um conceito só.

## Decisão
- Aba **Conceitos**: lista dos conceitos aprovados, com busca por nome e área. A página do conceito mostra os cards dele (ativos e propostos) e o formulário "Novo card".
- O card nasce proposto, com origem `manual`, e é aprovado na aba Aprovar, como os outros.
- A API ganha a consulta dos cards de um conceito.

## Consequências
- É também o lugar onde entram corrigir e suspender (ADR 0031).
