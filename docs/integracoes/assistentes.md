# Guia do Sabiá para assistentes

Para o Dot, o Claude, o ChatGPT ou o Codex. Situação em 11/12/2026.

O Sabiá é a plataforma de estudos do Rafael, baseada em recuperação de memória. Ele é a fonte do que foi estudado e revisado. Você **lê** a atividade, **anota** o que falta aprender e as dúvidas dele e **propõe** conteúdo. Você nunca responde um card, resolve uma dúvida, confirma um resultado, aprova, edita, suspende, muda intervalo ou liga a automação: não há ferramenta para isso.

## Conexão

| | |
|---|---|
| Endereço | `https://estudos-mcp.exemplo.com/mcp` (MCP, Streamable HTTP; endereço de exemplo, o real é configuração de quem hospeda) |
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
| `consultar_fila_de_aprendizado` | `andamento`, `prioridade`, `termo` | não |
| `registrar_na_fila_de_aprendizado` | `itens*` (1 a 20) | anota |
| `consultar_duvidas` | | não |
| `registrar_duvida` | `duvidas*` (1 a 20) | anota |
| `consultar_tentativas` | | não |
| `registrar_tentativa` | `fonte*`, `atividade*`, `questoes*` (1 a 60), `feita_em` | anota |
| `propor_cards` | `conceito_id*`, `cards*` | propõe |
| `registrar_despejo` | `texto*`, `conceitos_novos`, `cards_para_conceitos` | propõe |

Cada card é `{frente, verso, duvidoso}` e, de pergunta e resposta, é só isso. Há mais dois tipos (ADR 0056): `tipo: "multipla_escolha"` (`frente` é o enunciado, `verso` explica a certa, e vão `alternativas`, de 3 a 5, e `correta`, a posição a partir de 0; escreva a questão você mesmo, nunca copie de lista, simulado ou prova) e `tipo: "termo"` (`frente` é a palavra, `verso` é o que é, e vão `como_funciona` e `onde_aparece`). `propor_cards` e `registrar_despejo` aceitam também `modelo`: o nome do modelo que escreveu os cards, como ele se identifica (fica registrado, sem comprovação). Conceito novo é `{nome, area, nivel, cards}`, com `nivel` `basico`, `intermediario` ou `avancado`. `cards_para_conceitos` é `[{conceito_id, cards}]`. Um despejo aceita no máximo 15 conceitos novos e 40 cards. `consultar_conceitos` mostra até 50 e diz quantos ficaram de fora.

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

## Fila de aprendizado: o que ele ainda não estudou (ADR 0047)

Card é só para o que o Rafael **já estudou**. O que apareceu num projeto, curso, livro ou conversa e ele ainda não estudou vai para a fila. Registrar não cria conceito nem card, e marcar como estudado também não.

O método dele: problema real → fundamentos teóricos → implementação → testes e reflexão → revisão no Sabiá → documentação no Segundo Cérebro → utilização e melhoria. A fila é o começo; o card vem na revisão, depois de estudar.

1. `consultar_fila_de_aprendizado` primeiro. Ela traz à parte, em `descartados`, o que ele recusou: não registre esses assuntos, nem com outras palavras. Se o assunto já está lá com outro nome ("N+1" e "Consultas N mais 1"), use o nome que está: o servidor não reconhece sinônimo.
2. `registrar_na_fila_de_aprendizado`:

```json
{"itens": [{
  "nome": "Idempotência",
  "area": "Sistemas Distribuídos",
  "prioridade": "alta",
  "origem": "projeto",
  "origem_detalhe": "automações",
  "contexto": "O mesmo evento pode chegar duas vezes e não pode duplicar registro."
}]}
```

- `origem`: `projeto`, `curso`, `livro`, `artigo`, `conversa` ou `outro`.
- `prioridade`: `alta` (trava o que ele está fazendo agora), `media` ou `baixa`. É sugestão sua; depois de criado, só ele muda, na PWA. O mesmo vale para o andamento.
- `contexto` até 500 caracteres. **Nunca** nome de empresa ou de cliente, dado interno do trabalho, dado pessoal nem enunciado de prova. O servidor recusa e-mail e número longo, e só isso.

| Desfecho | O que aconteceu | O que fazer |
|---|---|---|
| `criado` | entrou na fila | avisar em uma linha |
| `ja_na_fila` | nada mudou | não insistir |
| `reaberto` / `aprofundado` | com `aprofundar: true`, guardou o novo motivo; o estudado ou adiado voltou a pendente | avisar |
| `parecido` | **não** entrou: há um item de nome parecido, devolvido em `item` | se é o mesmo assunto, deixar; se é outro, repetir com `confirmo_que_e_diferente: true` |
| `descartado` | **não** entrou: ele descartou esse assunto | não insistir; só ele restaura, na PWA (ADR 0050) |

`item.conceito_id` preenchido quer dizer que o Sabiá já tem um conceito com esse nome: veja os cards em `consultar_conceitos` e não proponha de novo.

## Diário de dúvidas (ADR 0053)

Dúvida é uma pergunta de entendimento que surgiu estudando e ainda não tem resposta ("Por que o webhook chega duas vezes?"). Assunto a estudar vai para a fila; o que ele já estudou vira card; a pergunta em aberto vem para cá.

```json
{"duvidas": [{
  "pergunta": "Por que o webhook pode chegar duas vezes?",
  "origem": "projeto",
  "origem_detalhe": "automações"
}]}
```

- Anote só quando ele disser que ficou com a dúvida ou pedir. Não invente dúvidas por ele.
- `conceito_id` só quando a dúvida é claramente sobre um conceito que `consultar_conceitos` devolveu.
- Desfechos: `criada`; `ja_registrada` (aberta ou resolvida, nada mudou); `descartada` (ele recusou: não insista nem reescreva).
- Só ele resolve, reabre ou descarta, na PWA. `consultar_duvidas` traz o que ele escreveu ao resolver.
- Os mesmos limites de texto da fila: nada de empresa, cliente, dado interno, dado pessoal ou enunciado de prova.

## Caderno de erros (ADR 0054)

Quando ele mandar o resultado ou o gabarito de uma fixação, lista, simulado ou prova, registre por questão. **Nunca** o enunciado, as alternativas ou a resposta.

```json
{"fonte": "lista", "atividade": "Lista 2 de redes", "feita_em": "2026-12-10",
 "questoes": [
   {"questao": 1, "conceito_id": "00000000-0000-0000-0000-000000000001", "acertou": true},
   {"questao": 2, "conceito_id": "00000000-0000-0000-0000-000000000002", "acertou": false,
    "tipo_de_erro": "confusao"}
 ]}
```

- O conceito vem de `consultar_conceitos`. Se não existe, proponha com `registrar_despejo` (conceito sem cards) e use o id de `conceitos_criados`.
- `tipo_de_erro`: `lacuna` (não sabia), `confusao` (trocou por outro conceito), `aplicacao` (sabia a teoria e errou ao usar), `interpretacao` (entendeu errado a pergunta) ou `descuido`. Na dúvida, pergunte a ele ou deixe de fora.
- `confianca` só se ele disser. Sem `feita_em`, vale hoje; informe o dia quando souber, para a mesma lista não entrar duas vezes.
- Use sempre o mesmo nome para a mesma atividade.
- **Nada conta até ele confirmar** na aba Aprovar. Diga isso.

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

## Texto para colar nas instruções de cada projeto

Para o ChatGPT (instruções do projeto), o Claude (instruções do projeto) ou o Claude Code (`CLAUDE.md`):

> Você tem o conector do Sabiá. Quando aparecer, neste trabalho, um conceito técnico que eu preciso aprender e ainda não estudei, consulte a fila de aprendizado e registre lá (sem criar card), com a origem, o porquê em uma frase e a prioridade que você sugere. Me diga em uma linha o que registrou. Se eu disser que fiquei com uma dúvida, anote com `registrar_duvida`. Se eu mandar o resultado de uma lista, simulado ou prova, registre com `registrar_tentativa`, sem o enunciado. Só proponha card do que eu disser que já estudei. Nunca escreva no Sabiá nome de empresa ou cliente, dado interno ou dado pessoal.

## Texto para colar no Dot

> Use o conector do Sabiá como fonte do que estudei e revisei. Fuso America/Sao_Paulo; o dia de estudo vira às 03:00.
> 08h00, todo dia: agenda, conflitos, e-mails e prazos relevantes, três prioridades; do Sabiá, `consultar_revisoes`; sono da última noite só se o arquivo de saúde estiver atualizado.
> 21h30, todo dia: compare o planejado com a evidência (`consultar_historico`, `consultar_despejos`, `consultar_revisoes`); se estudei, ofereça um despejo; saúde pelo arquivo do dia; se não houver registro de água, pergunte uma vez; junte as dúvidas importantes numa pergunta curta.
> Domingo 18h00: `resumo_de_estudo` da semana, `listar_propostas` para as exceções, planejado × feito, até três ajustes testáveis, radar de cursos e hackathons (sem vagas nem bolsas), e diga o horário de corte dos dados.
> Falta de dado é "desconhecido", nunca falha nem zero. Não envie mensagens nem altere a agenda sem eu autorizar. Siga as regras de cards e de evidência do guia do Sabiá.
