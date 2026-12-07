# 0037 — Confiança antes de revelar a resposta

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 2 (item 6); ADR 0018; decisão do Rafael ao aprovar o plano de 2026-12-07

## Contexto
A calibração compara a confiança marcada antes com o acerto depois. Uma revisão feita sem a marca nunca mais pode ser calibrada. A ADR 0018 deixava a confiança para a F2.

## Decisão
- **Muda o momento previsto na ADR 0018:** entra antes de a plataforma ir ao ar.
- Quatro graus: `chutando`, `talvez`, `seguro`, `certeza`. É opcional: se o Rafael pular, fica vazio.
- Marcada antes de revelar (teclas Q, W, E, R; botões no iPhone). A nota continua depois (teclas 1 a 4).
- Fica gravada na revisão e vai no evento `RevisaoRegistrada`.
- A calibração é calculada por código na Avaliação (ADR 0008).

## Consequências
- Coluna opcional em `pratica.revisao`, e o evento ganha um campo.
