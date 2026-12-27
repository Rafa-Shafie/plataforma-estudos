# Glossário do domínio

Linguagem ubíqua da plataforma. Em conversa, em documentação e no código, cada termo tem **um** sentido. No código os identificadores usam o termo em português sem acento (`Conceito`, `EstimadorDeDominio`). Termo novo entra aqui antes de entrar no código.

Contextos: **CON** Conhecimento · **PRA** Prática · **AVA** Avaliação · **ING** Ingestão · **CUR** Currículo · **TRA** transversal.

> Cuidado com a palavra "domínio": é a camada do DDD (`dominio/`) **e** o quanto se sabe de um conceito. No código, o segundo sentido sempre aparece qualificado: `DominioDoConceito`, `EstimadorDeDominio`.
>
> Cuidado com "nível" e "meta", que sempre aparecem com o complemento: nível do conceito, nível de evidência, nível-alvo; meta de retenção, meta de estudo.

## Conhecimento

| Termo | Definição | Ctx |
|---|---|---|
| **Conceito** | Unidade fina de conhecimento (ex.: "rotação em AVL"). Nunca é apagado. | CON |
| **Área** | Agrupamento de conceitos (ex.: "Árvores"). As métricas vivem no conceito fino e são exibidas somadas por área. Até a F3 é texto livre. | CON |
| **Espaço** | Conjunto de áreas que o Rafael estuda à parte (ex.: Tecnologia, Inglês), com fila, meta de novos e foco próprios. Ele cria quantos quiser. Cada área está em um espaço só, e o conceito segue a sua área (ADR 0064). | CON |
| **Espaço padrão** | O espaço que recebe a área ainda sem espaço e o conceito sem área. Existe sempre e não pode ser tirado (ADR 0064). | CON |
| **Eixo de fundamentos** | Agrupamento transversal às disciplinas: hardware e arquitetura, sistemas operacionais, redes, algoritmos e matemática, dados, engenharia de software. | CON |
| **Relação entre conceitos** | Ligação que forma o grafo: pré-requisito ("A precisa de B"), parte de, relacionado, ponte (entre disciplinas) e explica (ferramenta → mecanismo → fundamento). | CON |
| **Pré-requisito** | O conceito que é preciso saber antes de outro ("A precisa de B"). Ninguém precisa de si mesmo, direta nem indiretamente. O assistente liga; o Rafael liga e tira, e o que ele tirou o assistente não recria (ADR 0062). | CON |
| **Escada do porquê** | Ferramenta → mecanismo → fundamento. Uma resposta de trade-off só passa se chegar ao mecanismo. | CON |
| **Termo** | Palavra de mecanismo (offset, partição, ack, idempotência…) com três camadas: o que é, como funciona, onde aparece. O teste é explicar, nunca reconhecer. | CON |
| **Nível do conceito** | Até onde o conceito vai, na régua do profissional de TI: básico (o esperado de um júnior numa entrevista), intermediário (usa com autonomia e explica trade-offs) ou avançado (explica o mecanismo por dentro e os limites). | CON |
| **Situação** | Governança de um conceito: proposto, aprovado ou descartado. | CON |
| **Estado de revisão** | Ciclo de vida de um conceito: **ativo**, **manutenção** ou **dormente**. Troca sozinho; o Rafael pode corrigir. Entra na F3. | CON |
| **Ativo** | O conceito está sendo estudado agora ou é pré-requisito do que se estuda; revisa cards finos. | CON |
| **Manutenção** | Conceito já consolidado; revisa uma pergunta integradora por área. | CON |
| **Dormente** | Conceito sem revisão por ora; o aquecimento o reativa na hora certa. | CON |
| **Reativação** | Volta de um conceito a ativo, em geral pelo aquecimento. | CON |
| **Importância** | Peso do conceito no grafo (quantos dependem dele); define a meta de retenção. | CON |
| **Projeção do grafo** | Cópia de leitura do grafo no Neo4j, reconstruível a partir do Postgres. | CON |
| **Fila de aprendizado** | O que o Rafael identificou que precisa aprender e ainda quer estudar. Não é revisão: registrar ou concluir um item não cria conceito nem card. | CON |
| **Item da fila** | Um assunto na fila: nome, área, prioridade, origem, contexto (por que aprender), data de registro e andamento. Não é um conceito; mostra o conceito de mesmo nome, se houver. | CON |
| **Andamento** | Onde o item da fila está: pendente, em estudo, estudado ou adiado. Quem muda é o Rafael. Não se confunde com a situação nem com o estado de revisão. | CON |
| **Prioridade** | Alta, média ou baixa. Ordena a fila; a baixa continua à vista. | CON |
| **Origem do item** | De onde veio a necessidade: projeto, curso, livro, artigo, conversa ou outro, com o nome se ajudar. | CON |
| **Aprofundar** | Pedir mais de um assunto que já está na fila: guarda o novo motivo e reabre o estudado ou adiado, sem criar outro item. | CON |
| **Item descartado** | Assunto que o Rafael tirou da fila. Fica guardado, pode ser restaurado e o assistente não o registra de novo. Não é um andamento (ADR 0050). | CON |
| **Outbox** | Tabela de eventos a publicar, escrita na mesma transação do dado; alimenta a projeção sem divergir e guarda o histórico. | TRA |

## Prática

| Termo | Definição | Ctx |
|---|---|---|
| **Card** | Pergunta de recuperação ligada a um conceito, com agenda de revisão. | PRA |
| **Revisão** | Uma resposta a um card, que atualiza a agenda. Fica registrada para sempre. | PRA |
| **Anulada** | Revisão desfeita pelo Rafael: continua no histórico, mas não conta (ADR 0032 e 0052). | PRA |
| **Prévia do intervalo** | O tempo que cada nota deixaria o card sem vencer, mostrado nos botões de nota antes de responder. | PRA |
| **Nota** | A resposta do Rafael a uma revisão: errei, difícil, bom ou fácil. | PRA |
| **Lembrete** | O aviso diário no iPhone, na hora escolhida pelo Rafael, só quando há card para revisar. Leva a quantidade, nunca o conteúdo (ADR 0055). | PRA |
| **Aparelho do lembrete** | Um navegador em que o lembrete foi ligado. | PRA |
| **Confiança** | Grau de certeza marcado **antes** de revelar a resposta: chutando, talvez, seguro ou certeza. | PRA |
| **Dia de estudo** | O dia do Rafael para a meta e o histórico: vira às 03:00 no fuso dele, não à meia-noite. | PRA |
| **Proposto** | Conceito ou card sugerido (pela IA ou por um despejo) que só vale depois que o Rafael aprova, ou a aprovação automática que ele ligou. | TRA |
| **Propostas** | O que espera a decisão do Rafael na tela de aprovação: cada conceito proposto e cada card proposto, agrupados por conceito. É o número da aba "Aprovar". | TRA |
| **Aprovar tudo** | Aprovar o conceito (se ainda proposto) e todos os cards propostos dele de uma vez, numa transação. | TRA |
| **Aprovação automática** | Interruptor do Rafael: ligado, o card proposto por um assistente que passa nas conferências entra direto na revisão. | PRA |
| **Retido** | Card que a aprovação automática deixou na fila, com o motivo à vista. | PRA |
| **Duvidoso** | Marca do assistente quando não tem certeza do verso; só serve para segurar o card. | PRA |
| **Conferência** | Segunda opinião, de outro modelo (Claude Opus), sobre um card proposto que ia entrar sozinho. Só existe com a aprovação automática e a conferência ligadas. | PRA |
| **Parecer** | O que a conferência disse de um card: aprovar, corrigir ou reter, com o motivo e o modelo que conferiu. | PRA |
| **Lote** | Os cards que o Rafael aprovou de uma vez em "aprovar tudo o que espera"; os ainda não respondidos podem voltar para a fila. | PRA |
| **Descartar** | Recusar uma proposta. Descartar um conceito descarta junto os cards propostos dele. O que já foi aprovado nunca é descartado nem apagado. | TRA |
| **Suspenso** | Card aprovado fora da revisão por decisão do Rafael; não é apagado e pode voltar. | PRA |
| **Arquivo** | Onde o Rafael guarda, por área, os cards do que não está estudando agora. Card arquivado não aparece na revisão nem na aprovação, não é apagado e continua contando para não repetir. | PRA |
| **Está errado** | Botão da revisão, depois de ver a resposta: suspende o card na hora, sem nota. | PRA |
| **Corrigir** | Mudar a frente ou o verso de um card já aprovado, guardando a versão anterior. A agenda é mantida, salvo se o Rafael pedir para tratar como novo. | PRA |
| **Origem do card** | De onde o card veio: manual (o Rafael escreveu), despejo ou assistente (a IA propôs fora de um despejo). | PRA |
| **Vencido** | Card cuja revisão chegou. Se a agenda é por dia, vence desde a virada do dia de estudo em que cai (como no Anki); se é por hora (passos de minutos), na hora exata. | PRA |
| **Card novo** | Card aprovado que nunca foi respondido. A meta de novos vale só para ele. | PRA |
| **Card de múltipla escolha** | Card com enunciado, de 3 a 5 alternativas, uma certa, e a explicação dela. Só com questão escrita pelo Rafael ou pela IA, nunca copiada de lista, simulado ou prova (ADR 0056). | PRA |
| **Card de termo** | Card de uma palavra de mecanismo, com três camadas: o que é, como funciona e onde aparece. O teste é explicar, nunca reconhecer (ADR 0056). | PRA |
| **Meta de novos** | Quantos cards novos o Rafael quer ver por dia, em cada espaço (ADR 0064). Não é teto: cumprida, "Continuar com cards novos" traz mais, um por vez (ADR 0048). | PRA |
| **Foco** | As áreas e os cursos que o Rafael marcou como os do momento: a meta de novos do dia só usa cards delas e dos conceitos ligados a eles. Vale dentro de cada espaço; os vencidos vêm do espaço inteiro (ADR 0059, 0061 e 0064). | PRA |
| **Não quero este assunto** | Suspender de uma vez todos os cards ativos de um conceito, com volta (ADR 0060). | PRA |
| **Ficaram de fora** | Os retidos, quando a aprovação automática está ligada: ficam recolhidos e não cobram (ADR 0060). | PRA |
| **Aguardando** | Card que ainda vence hoje, mais tarde: em geral um card errado, que volta em minutos (agenda por hora). Quando a fila acaba, a sessão espera por ele, como no Anki. | PRA |
| **Agendador** | Porta que decide quando revisar de novo (FSRS por trás). | PRA |
| **Sessão** | Período de estudo de um espaço: aquecimento, revisões e novidades, dentro do orçamento. | PRA |
| **Aquecimento** | Recuperação dos pré-requisitos antes da revisão do dia: até 5 cards por dia em cada espaço, dos pré-requisitos diretos do que está na fila e do mesmo espaço, só cards já respondidos. Pode ser pulado e vale como revisão (ADR 0062 e 0064). | PRA |
| **Sondagem** | Pergunta sobre conceito ainda não testado, misturada ao aquecimento ou à revisão, para gerar evidência. | PRA |
| **Trava leve** | Aviso no card quando um pré-requisito nunca foi testado ou teve "errei" na última resposta, com o nome. Nunca bloqueia (ADR 0062). | PRA |
| **Orçamento diário** | Teto fixo de revisões por dia; a plataforma escolhe as de maior valor. | PRA |
| **Meta de retenção** | Percentual de lembrança desejado por importância (central ~90%, periférico ~80%). | PRA |
| **Intercalação** | Misturar assuntos na mesma sessão em vez de agrupá-los. | PRA |
| **Zoom** | Descer de uma pergunta integradora da área para os cards finos quando o Rafael erra. | PRA |
| **Pergunta integradora** | Pergunta única que cobre uma área em manutenção. | PRA |
| **Profundidade** | Lembrar (cards) → explicar (Feynman) → aplicar (exercício, projeto) → conectar (ponte). | PRA |
| **Tentativa** | Resposta a uma questão de fixação, lista, simulado ou prova (conceito, acerto, tipo de erro, confiança). O enunciado não é guardado. Só conta depois de confirmada pelo Rafael (ADR 0054). | PRA |
| **Atividade** | A lista, o simulado ou a prova de onde a tentativa veio, pelo nome (ex.: "Lista 2 de redes"). | PRA |
| **Tipo de erro** | Lacuna (não sabia), confusão (trocou por outro conceito), aplicação (sabia a teoria e errou ao usar), interpretação (entendeu errado a pergunta) ou descuido (pressa ou atenção). | PRA |
| **Dúvida** | Pergunta de entendimento que surgiu estudando; fica aberta até o Rafael marcá-la como resolvida, podendo escrever o que entendeu. Pode se ligar a um conceito. Não vira card (ADR 0053). | PRA |
| **Lista** | Lista de exercícios de um módulo; conta ponto e é a melhor prática. | PRA |
| **Simulado** | Prova de treino com gabarito ao terminar; vale 2 pontos extras (a confirmar). | PRA |
| **Plano da semana** | Plano calculado por algoritmo, sem LLM. | PRA |

## Avaliação

| Termo | Definição | Ctx |
|---|---|---|
| **Progresso** | A tela do quanto o Rafael revisou e de como se saiu (ADR 0049). Não mede tempo nem domínio. | AVA |
| **Acerto** | Resposta com nota difícil, bom ou fácil. Errei é o contrário. | AVA |
| **Primeira resposta do dia** | A primeira de um card no dia de estudo. Só ela conta no aproveitamento e na confiança; as repetições entram no volume. | AVA |
| **Aproveitamento** | Parte de acertos nas primeiras respostas, de uma área, de um conceito ou de tudo. Não é o domínio do conceito. | AVA |
| **Faixa do aproveitamento** | Bem (85% ou mais), mais ou menos (60% a 84%), mal (menos de 60%) ou dados insuficientes (menos de 5 respostas). | AVA |
| **Achava que sabia** | Marcou seguro ou certeza e errou. | AVA |
| **Achava que não** | Marcou chutando e acertou. | AVA |
| **Recorte** | O período que o Progresso mostra: hoje, semana (de segunda a domingo), mês, ano ou tudo. | AVA |
| **Retrospectiva** | O ano visto de uma vez, na aba Progresso, de 15/12 a 15/01 (ADR 0049 e 0051). | AVA |
| **Dia com revisão** | Dia de estudo em que houve ao menos uma resposta. Conta dias, não tempo. | AVA |
| **Domínio do conceito** | Estimativa de quanto o Rafael sabe um conceito (BKT + Elo atrás de `EstimadorDeDominio`). | AVA |
| **Evidência** | Resultado observado ligado a um conceito, com fonte, peso, dificuldade do item e confiança declarada. Peso e dificuldade são calculados por código. | AVA |
| **Fonte de evidência** | De onde veio a evidência. Na faculdade, da mais fraca à mais forte: fixação ("Verificando o aprendizado"), lista, simulado, gabarito da AV. Repetir a mesma lista vale menos. | AVA |
| **Nível de evidência** | Quanto a plataforma sabe sobre o domínio num conceito: não testado, pouca evidência ou estimativa firme. Ausência de erro não é evidência. Firme com pelo menos 5 respostas ou tentativas em pelo menos 2 dias (ADR 0062). | AVA |
| **Calibração** | Quanto a confiança marcada combina com o acerto real (Brier score por área). | AVA |
| **Padrão de erro** | O mesmo tipo de erro em 3 conceitos diferentes nas atividades dos últimos 90 dias (ADR 0054). | AVA |
| **Gargalo** | Conceito com domínio baixo e muitos dependentes no grafo. | AVA |
| **Meta de estudo** | Meta de hábito, resultado, cobertura ou projeto, na semana, no mês, no semestre ou no ano. Nunca em horas. | AVA |
| **Prontidão** | Domínio ponderado pelo peso dos tópicos nas listas e simulados; sugere *a partir de quando* fazer a AV. | AVA |
| **Previsão da nota** | **Faixa** (nunca um número) para a nota de uma prova; registrada contra a nota real. | AVA |
| **Política de avaliação** | Regras de avaliação de um curso (prazo, AV/AVS, simulados, bônus), uma estratégia por instituição. | AVA |
| **AV** | Avaliação do período: 10 questões de múltipla escolha, vale 8. | AVA |
| **AVS** | Segunda chamada e substitutiva: substitui a AV se for maior. | AVA |
| **Prazo** | Janela dentro da qual a AV pode ser feita (a prova tem prazo, não data). | AVA |

## Currículo

| Termo | Definição | Ctx |
|---|---|---|
| **Curso** | Fonte organizada de estudo, de origem faculdade, autoral (o que o Rafael estuda por conta própria) ou externo. Tem nível-alvo. O que sai é marcado como removido e pode voltar (ADR 0061). | CUR |
| **Módulo** | Parte ordenada de um curso (ADR 0061). | CUR |
| **Disciplina** | Curso da faculdade, com política de avaliação. | CUR |
| **Material** | Referência de um módulo: título, tipo (artigo, paper, vídeo, livro, curso ou outro) e endereço opcional. Nunca o texto (ADR 0061). | CUR |
| **Ementa** | Lista oficial de assuntos de uma disciplina, organizada em tema → módulo; ponto de partida dos conceitos propostos. | CUR |
| **Nível-alvo** | Até onde o Rafael quer ir num curso, na mesma régua do nível do conceito. "Núcleo", na grade, é o nível-alvo avançado. | CUR |
| **Só acompanhar** | Modo de uma disciplina com prazos e notas, sem conceitos nem cards. É um modo, não um nível. | CUR |
| **Grade** | Ordem padrão das disciplinas por semestre. Não trava nada. | CUR |
| **Projeto** | Problema real do Rafael decomposto num subgrafo de conceitos, com restrições; cada conceito aparece como já sei, relembrar, aprender ou novo. | CUR |

## Ingestão

| Termo | Definição | Ctx |
|---|---|---|
| **Despejo** | O que o Rafael lembra de uma aula ou prova, escrito de memória, sem consulta. Depois de prova, guarda assunto e dúvida, nunca o enunciado. | ING |
| **Conceito proposto** | Conceito sugerido a partir de ementa ou despejo, que só entra no grafo com aprovação do Rafael. | ING |
| **Deduplicação** | Detectar conceitos repetidos entre fontes (embeddings). | ING |
| **Importação retroativa** | Trazer para o grafo o que já foi estudado (semestres 1 a 4, cursos feitos), com diagnóstico adaptativo. | ING |

## Ainda em aberto

- Regras de **bônus** de simulados e listas, e se há teto de pontuação (briefing, seção 12, item 7).
- Valores iniciais de **orçamento diário** e **metas de retenção** (calibrar com uso).
- Como o card **ponte** liga dois conceitos (F4).
