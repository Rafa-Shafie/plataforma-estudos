# 0008 — LLM nunca calcula métrica, plano nem nota

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (plano da semana, tutor), seção 4 (descartados) e seção 7 (item 6)

## Contexto
O ChatGPT e o Claude conversam com a plataforma por MCP. Números gerados por modelo de linguagem são imprevisíveis e gastam tokens.

## Decisão
- Métricas (domínio, retenção, calibração, prontidão), plano da semana e previsão de nota são **calculados por código determinístico** e testável. Nenhum LLM os calcula, arredonda ou "ajusta".
- O LLM conversa, corrige e **propõe** (conceitos, cards, lacunas do despejo); o Rafael aprova.
- O roteiro do tutor (Feynman + socrático) é servido pela plataforma (`iniciar_tutor`) e é igual no ChatGPT e no Claude. As ferramentas MCP devolvem números prontos.
- SDK de LLM só no adaptador de saída da Ingestão (embeddings), por import-linter (ADR 0004).

## Consequências
- O import-linter barra o SDK de LLM fora da Ingestão, mas não impede um LLM externo de repetir ou distorcer um número que a plataforma devolveu. Isso é mitigado por contrato de ferramenta MCP (resposta estruturada) e por revisão.
- Plano da semana e métricas não gastam tokens.
