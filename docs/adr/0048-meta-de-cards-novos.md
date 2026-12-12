# 0048 — Os 10 cards novos viram meta, não teto

- **Status:** Aceita (2026-12-12) · **Data:** 2026-12-12 · **Origem:** pedido do Rafael em 2026-12-12; muda o limite diário da ADR 0018

## Contexto
A ADR 0018 limitou em 10 os cards novos por dia, para não criar dívida de revisão. No uso, o limite impede estudar mais num dia em que o Rafael quer.

## Decisão
1. Os 10 passam a ser a **meta** de cards novos do dia. Até a meta, a sessão traz os novos como antes.
2. Cumprida a meta, a revisão oferece **"Continuar com cards novos"**: um card novo por vez, até o Rafael parar. Não há um segundo teto.
3. Para a meta conta só o card novo que ele respondeu. Os vencidos continuam sem corte.
4. Continuar vale só para a sessão aberta: ao reabrir, a meta volta a valer.
5. Só o Rafael continua, pela PWA. O MCP não ganha nada.
6. No domínio o parâmetro passa a se chamar `meta_de_novos_por_dia`. A variável `ESTUDOS_LIMITE_DE_NOVOS` e o campo `limite_de_novos_por_dia` do MCP mantêm o nome, para não quebrar a configuração nem os conectores.

## Consequências
- Cada card novo gera revisões nos dias seguintes, e nada trava o excesso. A tela mostra quantos novos já foram no dia.
- O orçamento diário previsto para a F3 pode rever esta decisão.

## Alternativas descartadas
- Botão "Estudar mais 10": lote fixo, quando ele pode querer menos.
- Tirar o limite de vez: todos os cards aprovados apareceriam no mesmo dia.
