# 0010 — REST e MCP são portas para os mesmos casos de uso

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (interfaces) e seções 5.1 e 5.4

## Contexto
O rápido e repetitivo (revisar cards) fica na PWA; o que pede conversa ou visão fica no ChatGPT (preferido, para poupar o limite do Claude) ou no Claude, via MCP.

## Decisão
- PWA (REST/FastAPI) e MCP são **adaptadores de entrada** que chamam os **mesmos casos de uso** da camada de aplicação. Regra de negócio não mora em rota nem em ferramenta MCP.
- O MCP usa o SDK oficial em Python (Streamable HTTP), com autenticação; o mesmo núcleo atende ChatGPT e Claude.
- Ferramentas da primeira versão (F1 em diante): `registrar_despejo`, `criar_cards`, `registrar_tentativa`, `registrar_simulado`, `registrar_nota`, `iniciar_tutor`, `consultar_fraquezas`, `plano_da_semana`, `status_do_curso`. Cada uma tem teste de contrato.
- Não haverá chat próprio: o ChatGPT e o Claude já são a interface de conversa.

## Consequências
- Adicionar uma interface nova é escrever um adaptador, não mexer na regra.
- O modelo de autenticação do MCP e do Cloudflare Access será detalhado na F1.
