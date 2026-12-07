# 0033 — Situação, estado de revisão e nível de evidência são coisas diferentes

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 2 (item 1)

## Contexto
O glossário chamava de "estado" a "situação do conceito: ativo, manutenção ou dormente", e o código chama de situação o proposto, aprovado e descartado. Um campo "status" acabaria misturando tudo.

## Decisão
- **Situação** (proposto, aprovado, descartado): governança, em Conhecimento, como está.
- **Estado de revisão** (ativo, manutenção, dormente): ciclo de vida, em Conhecimento, na F3 (ADR 0012).
- **Nível de evidência** (não testado, pouca evidência, estimativa firme): calculado na Avaliação a partir das evidências; nunca é um campo do conceito. Não errar não é o mesmo que saber.
- Nenhum campo se chama "status".

## Consequências
- Agora muda só a documentação.
- O evento previsto `ConceitoMudouDeEstado` se refere ao estado de revisão.
