# 0004 — Arquitetura garantida por ferramenta no CI

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (arquitetura), seção 7 (item 10) e seção 9 (agente degradar a arquitetura)

## Contexto
Quem escreve o código é um agente e quem aprova não lê código. Confiança não basta: a arquitetura precisa quebrar o build quando violada.

## Decisão
- **import-linter** (`.importlinter`) com contratos para: camadas dentro de cada contexto; isolamento entre contextos (só `contratos`); `compartilhado` e `contratos` sem dependência de camadas; ninguém importa `plataforma`; domínio, aplicação e contratos sem framework, banco, SDK nem biblioteca de algoritmo; Neo4j só nos adaptadores de saída de Conhecimento e Avaliação; SDK de LLM só no adaptador de saída da Ingestão.
- **ruff** (`banned-api`) proíbe `datetime.now/utcnow/today`, `time.time` e `random` fora de adaptadores e plataforma: tempo e acaso entram pela porta `Relogio` e afins.
- **mypy --strict** e **pytest** completam o pipeline `scripts/ci.py`, fonte única do CI (local e GitHub Actions).
- **Teste-sentinela** (`tests/arquitetura/test_sentinela.py`) planta violações numa cópia do código e exige que o lint-imports as reprove. Afrouxar um contrato quebra o teste.
- Mudar `.importlinter`, `.github/` ou esta lista exige aprovação explícita do Rafael.

## Consequências
- O import-linter só enxerga imports. "LLM não calcula métrica" e "Neo4j não é a verdade" são protegidos em parte por imports proibidos e em parte por revisão (ADRs 0006 e 0008). Não prometemos mais que isso.
- **Hook do Claude Code** (`.claude/settings.json` → `scripts/hooks/proteger_travas.py`): antes de o agente editar `.importlinter`, `.github/`, `docs/adr/`, `.claude/settings.json` ou o próprio hook, o Rafael precisa confirmar. Testado em `tests/arquitetura/test_hook_travas.py`.
- **Proteção da `main`** no GitHub (ativada em 2026-12-02, configuração em `.github/protecao-main.json`): só entra por PR com o CI verde e atualizado, vale também para administradores, sem push forçado nem exclusão. O hook nega alterá-la pela API; mudanças só pela tela do GitHub, pelo Rafael.
