# 0002 — Python ponta a ponta no back-end

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (linguagem) e seção 4 (stack)

## Contexto
As bibliotecas de FSRS e de knowledge tracing existem em Python, o SDK oficial de MCP também, e o Claude Code é fluente na linguagem.

## Decisão
Python 3.12+ no back-end inteiro. FastAPI (REST), SDK oficial de MCP (Streamable HTTP), SQLAlchemy + Alembic (persistência e migrações). Gerenciador de pacotes e ambiente: **uv**, com `uv.lock` versionado. Front da PWA decidido na F1 (sugestão: React + Vite).

## Consequências
- Um só ecossistema para API, MCP, agendador e estimadores.
- O front é a exceção (JavaScript/TypeScript) e fica fora das regras de camadas do back-end.
- `requires-python >= 3.12`, `.python-version` fixa a versão local e o CI.
