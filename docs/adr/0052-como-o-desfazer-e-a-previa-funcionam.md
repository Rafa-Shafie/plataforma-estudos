# 0052 — Como o desfazer da última resposta e a prévia do intervalo funcionam

- **Status:** Proposta · **Data:** 2026-12-16 · **Origem:** pedido do Rafael em 2026-12-16; detalha a ADR 0032
- **Detalha:** a ADR 0032 (aceita), que decidiu o quê; aqui, o como

## Contexto
A ADR 0032 decidiu que os botões de nota mostram o intervalo de cada nota e que dá para desfazer a última resposta, sem apagar a revisão. Faltava dizer o que é "a última", o que acontece com as revisões que já existem, como a Avaliação fica sabendo e como o intervalo aparece.

## Decisão
1. **"A última" é a revisão mais recente que não foi anulada, de qualquer card.** Só ela se desfaz. Desfeita, a anterior passa a ser a última (dá para desfazer duas seguidas, uma de cada vez). Não há limite de tempo: a regra é a ordem, não o relógio.
2. **O que desfazer faz:** a agenda do card volta a ser a de antes da resposta (um card que era novo volta a ser novo), a revisão ganha `anulada_em` (nunca é apagada nem editada) e sai o evento `RevisaoDesfeita`. Anulada não conta no limite de cards novos, no histórico lido pelo MCP, no Progresso nem na retrospectiva.
3. **Recusas (409):** a revisão não é a última, já foi anulada, o card saiu da revisão (suspenso, descartado ou no Arquivo) ou a revisão é **de antes desta mudança**. As que já existem não guardam a agenda de antes e **não se desfazem**; só valem as respostas dadas depois da migração 0011.
4. **Eventos:** `RevisaoRegistrada` ganha o id da revisão e passa a se chamar `pratica.revisao_registrada.v3`. O novo é `pratica.revisao_desfeita.v1`. As versões antigas continuam legíveis no outbox. A Avaliação marca a resposta como anulada pelo id da revisão (não apaga a linha) e relê o outbox sem contar em dobro.
5. **Prévia:** quem calcula é a porta `Agendador` (`previa`), sem gravar nada. A sessão devolve, para cada card, quantos segundos cada nota o deixaria sem vencer; a tela escreve em "min", "h", "d", "meses" ou "anos". É calculada ao abrir a sessão: para um card que ficou muito tempo na tela, o valor pode variar um dia.
6. **Na tela:** depois de cada resposta aparece "Você respondeu X. O card volta em Y. Desfazer" (tecla Z), até a próxima resposta. Desfeito, o card volta ao começo da fila, sem mostrar a resposta. Só o Rafael desfaz, pela PWA: não há ferramenta MCP para isso.

## Consequências
- Migração 0011: colunas novas em `pratica.revisao` (agenda de antes e `anulada_em`) e em `avaliacao.resposta` (`revisao_id` e `anulada_em`). As linhas que existem ficam como estão.
- A API ganha `POST /api/revisoes/{id}/desfazer`; a resposta de `POST /api/cards/{id}/resposta` passa a trazer `revisao_id`, e cada card da sessão traz `previa`.
- Um erro de nota **depois** de responder o card seguinte não se corrige pelo desfazer; isso continua sendo o caderno de erros (F2).

## Alternativas descartadas
- Apagar a revisão: o histórico é permanente (ADR 0022) e os eventos já foram para o outbox.
- Desfazer qualquer resposta do dia: a agenda do card já pode ter mudado por respostas posteriores.
- Reconstruir a agenda de antes a partir do histórico: o estado do FSRS não é reproduzível só com as notas.
