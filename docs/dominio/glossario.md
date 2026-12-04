# Glossário do domínio

Linguagem ubíqua da plataforma. Em conversa, em documentação e no código, cada termo tem **um** sentido. No código os identificadores usam o termo em português sem acento (`Conceito`, `EstimadorDeDominio`). Termo novo entra aqui antes de entrar no código.

Contextos: **CON** Conhecimento · **PRA** Prática · **AVA** Avaliação · **ING** Ingestão · **TRA** transversal.

> Cuidado com a palavra "domínio": é a camada do DDD (`dominio/`) **e** o quanto se sabe de um conceito. No código, o segundo sentido sempre aparece qualificado: `DominioDoConceito`, `EstimadorDeDominio`.

## Conhecimento

| Termo | Definição | Ctx |
|---|---|---|
| **Conceito** | Unidade fina de conhecimento (ex.: "rotação em AVL"). Nunca é apagado. | CON |
| **Área** | Agrupamento de conceitos (ex.: "Árvores"). As métricas vivem no conceito fino e são exibidas somadas por área. | CON |
| **Pré-requisito** | Relação "A precisa de B" entre conceitos. Forma o grafo. Há outros tipos de relação além dela. | CON |
| **Estado** | Situação do conceito: **ativo**, **manutenção** ou **dormente**. Troca sozinha; o Rafael pode corrigir. | CON |
| **Ativo** | O conceito está sendo estudado agora ou é pré-requisito do que se estuda; revisa cards finos. | CON |
| **Manutenção** | Conceito já consolidado; revisa uma pergunta integradora por área. | CON |
| **Dormente** | Conceito sem revisão por ora; o aquecimento o reativa na hora certa. | CON |
| **Reativação** | Volta de um conceito a ativo, em geral pelo aquecimento. | CON |
| **Importância** | Peso do conceito no grafo (quantos dependem dele); define a meta de retenção. | CON |
| **Projeção do grafo** | Cópia de leitura do grafo no Neo4j, reconstruível a partir do Postgres. | CON |
| **Outbox** | Tabela de eventos a publicar, escrita na mesma transação do dado; alimenta a projeção sem divergir. | TRA |

## Prática

| Termo | Definição | Ctx |
|---|---|---|
| **Card** | Pergunta de recuperação ligada a um conceito, com agenda de revisão. | PRA |
| **Revisão** | Uma resposta a um card, que atualiza a agenda. Fica registrada para sempre. | PRA |
| **Nota** | A resposta do Rafael a uma revisão: errei, difícil, bom ou fácil. | PRA |
| **Dia de estudo** | O dia do Rafael para o limite e o histórico: vira às 03:00 no fuso dele, não à meia-noite. | PRA |
| **Proposto** | Conceito ou card sugerido (pela IA ou por um despejo) que só vale depois que o Rafael aprova. | TRA |
| **Propostas** | O que espera a decisão do Rafael na tela de aprovação: cada conceito proposto e cada card proposto, agrupados por conceito. É o número da aba "Aprovar". | TRA |
| **Aprovar tudo** | Aprovar o conceito (se ainda proposto) e todos os cards propostos dele de uma vez, numa transação. | TRA |
| **Descartar** | Recusar uma proposta. Descartar um conceito descarta junto os cards propostos dele. O que já foi aprovado nunca é descartado nem apagado. | TRA |
| **Origem do card** | De onde o card veio (hoje: manual ou despejo). | PRA |
| **Vencido** | Card cuja revisão chegou. Se a agenda é por dia, vence desde a virada do dia de estudo em que cai (como no Anki); se é por hora (passos de minutos), na hora exata. | PRA |
| **Card novo** | Card aprovado que nunca foi respondido. O limite diário (10) vale só para ele. | PRA |
| **Aguardando** | Card que ainda vence hoje, mais tarde: em geral um card errado, que volta em minutos (agenda por hora). Quando a fila acaba, a sessão espera por ele, como no Anki. | PRA |
| **Agendador** | Porta que decide quando revisar de novo (FSRS por trás). | PRA |
| **Sessão** | Período de estudo: aquecimento, revisões e novidades, dentro do orçamento. | PRA |
| **Aquecimento** | 3 a 5 minutos de recuperação dos pré-requisitos antes de estudar um assunto. | PRA |
| **Trava leve** | Aviso e sugestão de reforço quando um pré-requisito está fraco. Nunca bloqueia. | PRA |
| **Orçamento diário** | Teto fixo de revisões por dia; a plataforma escolhe as de maior valor. | PRA |
| **Meta de retenção** | Percentual de lembrança desejado por importância (central ~90%, periférico ~80%). | PRA |
| **Intercalação** | Misturar assuntos na mesma sessão em vez de agrupá-los. | PRA |
| **Zoom** | Descer de uma pergunta integradora da área para os cards finos quando o Rafael erra. | PRA |
| **Pergunta integradora** | Pergunta única que cobre uma área em manutenção. | PRA |
| **Tentativa** | Resposta a uma questão de lista, simulado ou prova (acerto, tipo de erro, confiança). | PRA |
| **Tipo de erro** | Classificação do erro (ex.: lacuna, confusão, descuido). Lista a definir na F2. | PRA |
| **Confiança** | Grau de certeza marcado **antes** de revelar a resposta. | PRA |
| **Despejo** | O que o Rafael lembra de uma aula ou prova, escrito de memória, sem consulta. | PRA |
| **Lista** | Lista de exercícios de um módulo; conta ponto e é a melhor prática. | PRA |
| **Simulado** | Prova de treino com gabarito ao terminar; vale 2 pontos extras (a confirmar). | PRA |
| **Plano da semana** | Plano calculado por algoritmo, sem LLM. | PRA |

## Avaliação

| Termo | Definição | Ctx |
|---|---|---|
| **Domínio do conceito** | Estimativa de quanto o Rafael sabe um conceito (BKT + Elo atrás de `EstimadorDeDominio`). | AVA |
| **Calibração** | Quanto a confiança marcada combina com o acerto real (Brier score por área). | AVA |
| **Gargalo** | Conceito com domínio baixo e muitos dependentes no grafo. | AVA |
| **Prontidão** | Domínio ponderado pelo peso dos tópicos nas listas e simulados; sugere *a partir de quando* fazer a AV. | AVA |
| **Previsão da nota** | **Faixa** (nunca um número) para a nota de uma prova; registrada contra a nota real. | AVA |
| **Política de avaliação** | Regras de avaliação de um curso (prazo, AV/AVS, simulados, bônus), uma estratégia por instituição. | AVA |
| **AV** | Avaliação do período: 10 questões de múltipla escolha, vale 8. | AVA |
| **AVS** | Segunda chamada e substitutiva: substitui a AV se for maior. | AVA |
| **Prazo** | Janela dentro da qual a AV pode ser feita (a prova tem prazo, não data). | AVA |

## Ingestão

| Termo | Definição | Ctx |
|---|---|---|
| **Curso** | Fonte organizada de estudo (disciplina da faculdade, curso online). | ING |
| **Disciplina** | Curso da faculdade, com política de avaliação. | ING |
| **Material** | Vídeo, texto, podcast, lista ou simulado de um curso. | ING |
| **Ementa** | Lista oficial de assuntos de uma disciplina; ponto de partida dos conceitos propostos. | ING |
| **Conceito proposto** | Conceito sugerido a partir de ementa ou despejo, que só entra no grafo com aprovação do Rafael. | ING |
| **Deduplicação** | Detectar conceitos repetidos entre fontes (embeddings). | ING |
| **Importação retroativa** | Trazer para o grafo o que já foi estudado (semestres 1 a 4, cursos feitos), com diagnóstico adaptativo. | ING |

## Ainda em aberto

- Lista fechada de **tipos de erro** (F2).
- Regras de **bônus** de simulados e listas, e se há teto de pontuação (briefing, seção 12, item 7).
- Valores iniciais de **orçamento diário** e **metas de retenção** (calibrar com uso).
