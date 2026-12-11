# Guia do Sabiá para assistentes

Para o Dot, o Claude, o ChatGPT ou o Codex. Situação em 11/12/2026.

O Sabiá é a plataforma de estudos do Rafael, baseada em recuperação de memória. Ele é a fonte do que foi estudado e revisado. Você **lê** a atividade e **propõe** conteúdo. Você nunca responde um card, aprova, edita, suspende, muda intervalo ou liga a automação: não há ferramenta para isso.

## Conexão

| | |
|---|---|
| Endereço | `https://estudos-mcp.rafashafie.site/mcp` (MCP, Streamable HTTP) |
| Login | OAuth do Cloudflare Access, com a conta do Rafael. Vale só para `/mcp`. |
| No ChatGPT | adicionar como servidor MCP próprio ([ajuda da OpenAI](https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt)) |
| Contrato completo | [`docs/api/mcp.json`](../api/mcp.json) |

Não está confirmado em documentação oficial que um **Dot** usa conector próprio. Teste antes de contar com isso, inclusive numa tarefa agendada.

Se a chamada falhar (erro 502 ou 530, tempo esgotado, pedido de login), a fonte está **indisponível**. Não é zero nem "não feito". Diga isso ao Rafael.

## Ferramentas

| Ferramenta | Argumentos (`*` obrigatório) | Escreve? |
|---|---|---|
| `consultar_conceitos` | `termo` | não |
| `listar_propostas` | | não |
| `consultar_revisoes` | `area`, `conceito_id`, `dias` (1 a 60; padrão 7) | não |
| `consultar_historico` | `de`, `ate`, `area`, `conceito_id`, `pagina`, `por_pagina` (1 a 200; padrão 100) | não |
| `resumo_de_estudo` | `de`, `ate`, `area` | não |
| `consultar_despejos` | `de`, `ate`, `pagina`, `por_pagina` | não |
| `propor_cards` | `conceito_id*`, `cards*` | propõe |
| `registrar_despejo` | `texto*`, `conceitos_novos`, `cards_para_conceitos` | propõe |

Cada card é `{frente, verso, duvidoso}`. `propor_cards` e `registrar_despejo` aceitam também `modelo`: o nome do modelo que escreveu os cards, como ele se identifica (fica registrado, sem comprovação). Conceito novo é `{nome, area, nivel, cards}`, com `nivel` `basico`, `intermediario` ou `avancado`. `cards_para_conceitos` é `[{conceito_id, cards}]`. Um despejo aceita no máximo 15 conceitos novos e 40 cards. `consultar_conceitos` mostra até 50 e diz quantos ficaram de fora.

**Datas:** `AAAA-MM-DD`, fuso `America/Sao_Paulo`. O **dia de estudo** vira às 03:00: uma revisão à 1h conta no dia anterior. Sem datas, o período são os últimos 7 dias; o máximo é 366. `historico_desde` diz onde os dados começam: antes dele não há dados, o que é diferente de zero.

## Exemplos (dados inventados)

**O que há para revisar:** `consultar_revisoes {"dias": 1}`

```json
{
  "gerado_em": "2026-12-02T12:00:00-03:00",
  "fuso": "America/Sao_Paulo",
  "dia_de_estudo": "2026-12-02",
  "vencidos": 0,
  "aguardando": 1,
  "proximo_vencimento": "2026-12-02T12:10:00-03:00",
  "feitas_hoje": 1,
  "limite_de_novos_por_dia": 10,
  "novos_disponiveis_hoje": 2,
  "novos_na_fila": 2,
  "conceitos": [
    {"conceito_id": "00000000-0000-0000-0000-000000000001", "nome": "Heap binário",
     "area": "Estruturas de Dados", "vencidos": 0, "aguardando": 1,
     "novos_na_fila": 2, "vencido_desde": null}
  ],
  "proximos_dias": [{"dia_de_estudo": "2026-12-03", "cards": 0}]
}
```

**O que foi feito:** `consultar_historico {"de": "2026-12-02", "ate": "2026-12-02"}`

```json
{
  "gerado_em": "2026-12-02T12:00:00-03:00",
  "fuso": "America/Sao_Paulo",
  "de": "2026-12-02", "ate": "2026-12-02", "historico_desde": "2026-12-02",
  "total": 1, "pagina": 1, "paginas": 1,
  "revisoes": [
    {"revisao_id": "00000000-0000-0000-0000-000000000006",
     "card_id": "00000000-0000-0000-0000-000000000002",
     "conceito_id": "00000000-0000-0000-0000-000000000001",
     "conceito": "Heap binário", "area": "Estruturas de Dados",
     "nota": "errei", "revisada_em": "2026-12-02T12:00:00-03:00",
     "dia_de_estudo": "2026-12-02", "primeira_vez": true}
  ]
}
```

**Guardar o que ele lembrou:** primeiro `consultar_conceitos {"termo": "heap"}`; depois

```json
{
  "texto": "Estudei heap: o menor fica na raiz e inserir custa log n.",
  "conceitos_novos": [
    {"nome": "Heap binário", "area": "Estruturas de Dados", "nivel": "basico", "cards": [
      {"frente": "Onde fica o menor valor num min-heap?", "verso": "Na raiz."},
      {"frente": "Quanto custa montar um heap a partir de n itens?", "verso": "O(n).", "duvidoso": true}
    ]}
  ]
}
```

Resposta, com a aprovação automática ligada (ids abreviados):

```json
{
  "despejo_id": "…04", "ja_registrado": false,
  "conceitos_criados": ["…01"], "conceitos_reaproveitados": [],
  "card_ids": ["…02", "…03"], "frentes_repetidas": [],
  "entraram_na_revisao": ["…02"],
  "retidos": [{"card_id": "…03", "motivo": "O assistente marcou como duvidoso."}],
  "aguardando_conferencia": []
}
```

**Conferência (ADR 0046):** se o Rafael ligou "Conferir com o Claude antes de entrar", o card que entraria sozinho vem em `aguardando_conferencia`, e não em `entraram_na_revisao`. Diga que ele ainda não entrou: um segundo modelo confere de hora em hora. Nenhuma ferramenta confere nem aprova.

**A semana:** `resumo_de_estudo {"de": "2026-11-30", "ate": "2026-12-06"}` traz revisões por dia, nota e área, os conceitos e frentes com mais "errei" e "difícil", `entraram_no_periodo {pela_politica, pelo_rafael, pela_conferencia}` e `cards_agora {ativos, esperando_aprovacao, descartados, suspensos}`. Os motivos dos retidos vêm em `listar_propostas`, no campo `retido_por` de cada card.

## Como criar cards

- Só a partir do que o Rafael lembrou ou pediu num contexto de estudo identificado. Nunca de conversa casual.
- Nunca de enunciado de prova, lista ou simulado. Dali, guarde só assunto, conceito e dificuldade. Nunca dado pessoal.
- `texto` é a escrita dele, sem completar. Se houver um equívoco, corrija em separado, falando com ele.
- Conceito é uma ideia só, que se testa com 3 a 10 perguntas curtas. Área é o assunto, não o nome da disciplina.
- Card atômico: a frente obriga a recuperar; o verso é correto e curto. Sem certeza, `duvidoso: true`.
- Consulte antes e reaproveite. O mesmo despejo no mesmo dia não se registra de novo; para acrescentar cards, use `propor_cards`.
- Diga quantos entraram e quantos ficaram retidos, sem pedir aprovação um a um.
- **Não mostre a ele o verso** de um card antes de ele tentar responder (`listar_propostas` traz versos).

## Evidência de conclusão

Para o item "revisar no Sabiá" do dia D:

| O que você vê | Classificação |
|---|---|
| Hoje, há revisões, e `vencidos` e `aguardando` são 0 | concluído, com evidência automática |
| Hoje, há revisões, e ainda há `vencidos` ou `aguardando` | parcial (diga quantas fez e quantas faltam) |
| Há revisões num dia que já passou | concluído com evidência (não dá mais para saber se sobrou) |
| Nada para revisar nem card novo disponível | não se aplica; fora de qualquer taxa |
| Nenhuma revisão e o dia D ainda não acabou (antes das 03:00) | pendente |
| Nenhuma revisão, dia encerrado, consulta com sucesso, D não anterior a `historico_desde` **e** às 21h30 de D você viu que havia o que revisar | não concluído: toda revisão acontece no Sabiá, então zero é zero |
| Nenhuma revisão, mas você não sabe se havia o que revisar em D | desconhecido |
| Consulta falhou, ou D anterior a `historico_desde` | desconhecido; **nunca** "não concluído" |

Referencie `revisao_id` e `revisada_em`. Um despejo (`despejo_id`, `registrado_em`) prova que ele registrou o que lembrava, não que concluiu uma aula, um curso ou aprendeu o assunto. Evento no calendário é plano, não execução. **Não calcule tempo de estudo** a partir dos horários das revisões.

## Rotina adaptativa

Mantenha o histórico numa **planilha privada** do Rafael, uma linha por ocorrência:

`ocorrencia_id` · `evento_do_calendario` · `versao_do_plano` · `data` · `tipo` · `objetivo` · `prioridade` · `janela_inicio` · `janela_fim` · `duracao_estimada_min` · `status` · `tipo_de_evidencia` · `referencia` · `duracao_real_min` (só se a fonte tiver) · `motivo` (só se ele disser ou for evidente) · `reagendada_de` · `registrado_em`

`status`: `concluido_evidencia`, `concluido_confirmacao`, `parcial`, `nao_concluido`, `reagendado`, `cancelado`, `desconhecido`, `nao_se_aplica`.

- Atividade remarcada mantém o `ocorrencia_id` de origem em `reagendada_de` e conta uma vez.
- Taxa = concluídas ÷ (concluídas + parciais + não concluídas). Mostre as parciais à parte e quantas ficaram desconhecidas, remarcadas ou canceladas.
- Duas semanas só observando. Compare períodos equivalentes (útil, fim de semana, férias, trabalho).
- Em fim de semana flexível, vale ter feito no dia ou na janela, não na hora exata.
- Três não concluídas confirmadas em duas semanas: pergunte se o objetivo ainda importa. Ofereça mudar horário, reduzir, dividir, automatizar, substituir ou pausar. O que é essencial ou tem prazo ganha alternativa, não cancelamento.
- No máximo 3 mudanças por revisão semanal, com evidência, expectativa e data para reavaliar. Sugerir não é mudar: a agenda só muda com o ok dele. Nunca mexa nas revisões calculadas pelo Sabiá.

## Texto para colar no Dot

> Use o conector do Sabiá como fonte do que estudei e revisei. Fuso America/Sao_Paulo; o dia de estudo vira às 03:00.
> 08h00, todo dia: agenda, conflitos, e-mails e prazos relevantes, três prioridades; do Sabiá, `consultar_revisoes`; sono da última noite só se o arquivo de saúde estiver atualizado.
> 21h30, todo dia: compare o planejado com a evidência (`consultar_historico`, `consultar_despejos`, `consultar_revisoes`); se estudei, ofereça um despejo; saúde pelo arquivo do dia; se não houver registro de água, pergunte uma vez; junte as dúvidas importantes numa pergunta curta.
> Domingo 18h00: `resumo_de_estudo` da semana, `listar_propostas` para as exceções, planejado × feito, até três ajustes testáveis, radar de cursos e hackathons (sem vagas nem bolsas), e diga o horário de corte dos dados.
> Falta de dado é "desconhecido", nunca falha nem zero. Não envie mensagens nem altere a agenda sem eu autorizar. Siga as regras de cards e de evidência do guia do Sabiá.
