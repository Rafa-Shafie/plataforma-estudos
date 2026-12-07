# 0034 — Nível do conceito

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seções 2 (item 2) e 3

## Contexto
Saber até onde um conceito vai muda o que se cobra dele. O assistente já vai marcar o nível ao propor.

## Decisão (fatia 6b)
- O conceito ganha um nível **opcional**, na régua do profissional de TI:
  - `basico`: o que se espera de um júnior numa entrevista;
  - `intermediario`: usa com autonomia e explica trade-offs;
  - `avancado`: explica o mecanismo por dentro e os limites.
- O assistente propõe; o Rafael corrige na aprovação (e, depois de aprovado, pela ADR 0031).
- O nível é do conceito, não do que o Rafael sabe: não se confunde com o domínio nem com o nível de evidência.

## Consequências
- Coluna opcional, sem preencher nada para trás.
- Entra na API, nos formulários e nas ferramentas do MCP.
