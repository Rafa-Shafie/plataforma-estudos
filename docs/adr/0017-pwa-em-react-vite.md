# 0017 — PWA em React + Vite

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 4 (front da PWA, "decidir na F1") e seção 12 (item 2); decisão do Rafael

## Contexto
O briefing deixou para a F1 escolher entre React + Vite e uma alternativa mais simples. A PWA é a interface do rápido e repetitivo (revisar cards) e, na F3, deve mostrar o grafo de conceitos.

## Decisão
- A PWA é um app separado em `web/`, feito com **React + Vite + TypeScript** e plugin de PWA (instalável no iPhone e no Chrome do notebook).
- Fala com o back-end só pela API REST (ADR 0010). Nenhuma regra de negócio mora no front: ele exibe e envia respostas.
- O front **fica fora** das regras de camadas do back-end (import-linter, ruff e mypy são de Python). Ele ganha as próprias travas no CI, em job separado: lint, checagem de tipos e testes.
- O contrato da API é o ponto de encontro: o front usa tipos gerados do esquema OpenAPI do FastAPI, para não divergir do back-end.

## Consequências
- Segundo ecossistema (Node, npm, TypeScript) para manter, com lockfile versionado e CI próprio.
- Telas ricas (grafo na F3) e modo offline ficam possíveis.
- Em desenvolvimento são dois processos (API e Vite); em produção a API serve os arquivos compilados, para continuar com um processo só no notebook (ADR 0016).
- Sem API não há revisão: a PWA não tem regra própria nem dados duplicados.

## Alternativas descartadas
HTML simples gerado pelo Python (htmx): um processo só e sem segunda linguagem, mas limita as telas da F3.
