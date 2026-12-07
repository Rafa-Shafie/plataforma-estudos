# 0038 — Evidência genérica e nomes estáveis para os eventos

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 2 (item 7); ADR 0005 e ADR 0006

## Contexto
Além da revisão, fixação, lista, simulado, prova, explicação e projeto dizem algo sobre um conceito. Hoje o outbox grava como tipo de cada evento o caminho do módulo Python: renomear um arquivo quebraria a releitura do histórico. E o outbox tem uma marca só de "publicado".

## Decisão
- **Agora:** cada evento tem um **nome fixo e versionado** (ex.: `pratica.revisao_registrada.v1`) gravado no outbox. Mudou o formato, muda a versão.
- **F2:** tudo que diz algo sobre um conceito publica um evento. A **Avaliação escuta em processo** (ADR 0005) e mantém os próprios modelos de leitura.
- O outbox continua sendo o registro permanente, de onde se reconstrói, e a fonte da projeção no Neo4j (ADR 0006).
- O que a IA registrar como evidência (tentativa, veredito do tutor) **também nasce proposto** e só conta depois de confirmado na PWA.
- Pesos e dificuldade são calculados por código, nunca pelo LLM (ADR 0008).

## Consequências
- O publicador passa a usar um registro de nomes; um teste falha se um evento novo não tiver nome.
- O outbox está vazio, então não há nada para migrar.

## Alternativas descartadas
A Avaliação consumir o outbox, como o adendo descreve: com o Neo4j, seriam dois consumidores disputando uma marca só.
