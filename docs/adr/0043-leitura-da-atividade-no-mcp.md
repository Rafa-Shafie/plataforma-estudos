# 0043 — O MCP também lê o que foi estudado

- **Status:** Proposta · **Data:** 2026-12-10 · **Origem:** pedido do Rafael em 2026-12-10; acrescenta ferramentas à ADR 0027

## Contexto
Os assistentes veem conceitos e propostas, mas não o que foi revisado. Para um resumo do dia ou da semana, o Rafael teria de abrir a PWA e contar.

## Decisão
- **Quatro ferramentas, só de leitura:**
  - `consultar_revisoes`: o que está vencido, quantos novos cabem hoje e o que vence nos próximos dias, por conceito e área.
  - `consultar_historico`: as revisões feitas num período (id, card, conceito, área, nota, instante, dia de estudo) em páginas.
  - `resumo_de_estudo`: contagens por dia, área e nota num período; conceitos com mais "errei" e "difícil"; quantos cards estão ativos, esperando e descartados (e, com a ADR 0042, o que entrou sozinho).
  - `consultar_despejos`: os despejos de um período (id, instante e quantas propostas saíram), em páginas. Fica na Ingestão, que é dona deles.
- **Nunca devolvem o verso** de um card, para não entregar a resposta antes da tentativa. O texto do despejo também não sai.
- **Só o que o código conta** (ADR 0008). Domínio e retenção chegam na F3; tempo estudado não é métrica.
- Toda resposta diz quando foi gerada, o período e o fuso (`America/Sao_Paulo`), e desde quando há histórico, para "zero" não se confundir com "sem dados".
- Como as outras, a ferramenta só traduz; a regra mora no caso de uso (ADR 0010).

## Consequências
- Serve de evidência de conclusão: uma revisão feita tem id e instante; um horário na agenda não.
- O login é um só (ADR 0028): quem lê também pode propor. Separar leitura de escrita exigiria um segundo endereço, e fica para quando houver motivo.
