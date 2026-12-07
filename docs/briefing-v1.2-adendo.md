# Plataforma de Estudos — Adendo v1.2 ao briefing (07/12/2026)

> Lê-se junto com o briefing v1.1 (`docs/briefing.md`) e o relatório do Claude Code de 07/12/2026 (F0 e fatias 1 a 5 da F1 na main). Onde divergir, vale este adendo.
> Origem: conversa de maturação no Projetos Pessoais (01 a 07/12/2026), incluindo uma visita à Sala de Aula Virtual da Estácio.
> **Toda decisão nova ou alterada aqui vira ADR com status "proposta" até o ok do Rafael**, como o projeto já trabalha.
> Anexo: `docs/grade-estacio.md` (as 50 disciplinas da grade, com nível-alvo proposto e eixos).

## 0. O que muda, em resumo

1. **A plataforma vira um guia de estudo e carreira de longo prazo**, não só um app de revisão. O MVP não muda; o modelo de dados passa a nascer preparado para crescer.
2. **Dois eixos novos por conceito:** *nível do conceito* (básico, intermediário, avançado, na régua do profissional de TI) e *nível de evidência* (não testado, pouca evidência, estimativa firme). Não errar ≠ saber.
3. **Evidência genérica:** além da revisão, contam fixação, lista, simulado, prova, explicação (Feynman) e projeto, cada uma com peso.
4. **Profundidade:** lembrar → explicar → aplicar → conectar.
5. **Escada do porquê:** ferramenta → mecanismo → fundamento. Respostas de trade-off só passam se chegarem ao mecanismo.
6. **Currículo como estrutura:** cursos da faculdade, autorais (ex.: álgebra linear para IA) e externos (Alura, Udemy…), com tema → módulo, nível-alvo e grade de semestres.
7. **Novos recursos (em fases):** vocabulário, diário de dúvidas, padrões de erro, metas em quatro horizontes, relatórios semanal/mensal/semestral/anual, projetos como subgrafo, carreira, modo entrevista e leitura de artigos.
8. **Ritmo não muda:** poucos cards, orçamento atual (cerca de 15 min), limite de 10 novos por dia até a F3. O Rafael trabalha e estuda.

## 1. Respostas aos pontos em aberto (seção 8 do relatório)

Recomendações; viram ADR "proposta".

| # | Ponto | Recomendação | Por quê |
|---|---|---|---|
| 1 | Ferramentas do MCP na F1 e se ele aprova | **O MCP nunca aprova** (mantém a ADR 0019). Na F1, quatro ferramentas: `consultar_conceitos` (busca por nome e área, para o LLM reaproveitar em vez de duplicar), `registrar_despejo`, `propor_cards` (para um conceito existente) e `listar_propostas` | Aprovação humana é o freio contra erro e contra conteúdo injetado; sem a busca, o LLM cria duplicatas |
| 2 | Como o despejo vira proposta | **Primeiro caso de uso do contexto Ingestão**: `RegistrarDespejo` guarda o texto do despejo (são palavras do Rafael, não enunciado de prova) e, pelo contrato `ComandosDeConceitos`, cria as propostas com origem `despejo`, ligadas ao id do despejo. A análise de lacunas é do LLM, na conversa; a regra fica no caso de uso | Respeita "regra fora da ferramenta MCP" e deixa rastreável de onde veio cada proposta |
| 3 | Adicionar card a conceito aprovado pela PWA | **Sim**, na tela do conceito; o card nasce proposto como os outros | A API já aceita; é só tela |
| 4 | Corrigir conceito ou card aprovado | **Sim, com histórico.** Corrigir texto mantém a agenda do FSRS; uma opção "tratar como novo" reinicia o card. Em vez de descartar aprovado: **suspender** (sai da revisão, não é apagado) | Erro de digitação ou resposta imprecisa não podem exigir recriar; nada aprovado é apagado |
| 5 | Prévia do intervalo e desfazer | **Os dois, na F2.** Prévia nos botões ("1 min · 1 d · 4 d · 9 d"); desfazer só a última resposta da sessão | Baratos e muito usados; a prévia também ensina o espaçamento |
| 6 | Limite de 10 novos e retenção de 90% | **Mantém até a F3**, quando entram orçamento e metas por importância | Sem mudança |

## 2. O que mudaria no que já está construído

O construído está sólido (contextos, contratos, import-linter, outbox, FSRS atrás de porta, 445 testes). As mudanças são de **extensão do modelo**, e quanto antes, menor a migração:

1. **Separar três coisas que hoje podem se confundir no conceito:**
   - *situação* (proposto, aprovado, descartado) = governança, como está;
   - *estado de revisão* (ativo, manutenção, dormente) = ciclo de vida, entra na F3;
   - *nível de evidência* = derivado das evidências, calculado na Avaliação.
   Deixar isso explícito no glossário agora evita um campo "status" com significados misturados.
2. **Nível do conceito** (`basico`, `intermediario`, `avancado`) como campo do conceito, opcional por enquanto.
3. **"Área" livre → referência a estrutura.** Hoje `área` é texto. Na F3 vira referência a eixo/área e a tema/módulo de um curso. Planejar a migração (texto atual vira área inicial).
4. **Tipos de card além de `pergunta_resposta`:** `multipla_escolha` (questões de lista e simulado), `termo` (vocabulário), `trade_off` (comparação com resposta no nível do mecanismo), `explicacao` (Feynman: resposta livre), `ponte` (liga duas disciplinas). Entram aos poucos; o enum já pode prever.
5. **Origens além de `manual` e `despejo`:** `importacao`, `fixacao`, `lista`, `simulado`, `tutor`, `artigo`, `projeto`.
6. **Confiança antes de revelar** (calibração): campo opcional na resposta (`chutando`, `talvez`, `seguro`, `certeza`). Na PWA, uma tecla antes de revelar (ex.: Q, W, E, R) e 1 a 4 depois. Se o Rafael pular, fica vazio.
7. **Evidência genérica** (F2): `Revisao` continua sendo do contexto Prática, mas todo evento que diz algo sobre um conceito (revisão, tentativa de lista, simulado, explicação, marco de projeto) publica um evento no outbox que a **Avaliação** consome para calcular domínio e nível de evidência. A Avaliação nunca lê tabelas de outro contexto.
8. **Um quinto contexto, Currículo** (avaliar em ADR): dono de cursos (faculdade, autoral, externo), estrutura tema → módulo, ementa, nível-alvo, grade e semestres, projetos e artigos como fontes. Conhecimento continua dono dos conceitos e relações; Ingestão continua só processo (despejo, importação de PDF, leitura de artigo, decomposição de projeto, deduplicação). Se o Claude Code achar que cabe em Conhecimento, que diga por quê.

## 3. Termos novos para o glossário

- **Nível do conceito:** até onde o conceito vai, na régua do profissional de TI. Básico = o que se espera de um júnior numa entrevista; intermediário = usa com autonomia e explica trade-offs; avançado = explica o mecanismo por dentro e os limites.
- **Nível de evidência:** quanto a plataforma sabe sobre o domínio do Rafael num conceito: não testado, pouca evidência, estimativa firme. Ausência de erro não é evidência.
- **Evidência:** resultado observado ligado a um conceito, com fonte, peso, dificuldade do item e confiança declarada.
- **Fonte de evidência (do mais fraco ao mais forte, para a faculdade):** fixação ("Verificando o aprendizado") < lista < simulado < gabarito da AV. Questões da Estácio são de reconhecimento: contam como evidência de nível **básico**. Repetir a mesma lista vale menos (o Rafael pode lembrar a resposta, não o conceito).
- **Profundidade:** lembrar (cards) → explicar (Feynman) → aplicar (exercício, projeto) → conectar (ponte).
- **Escada do porquê:** ferramenta → mecanismo → fundamento. Ex.: Kafka × RabbitMQ → log só de acréscimo com offset controlado pelo consumidor × entrega com confirmação e remoção da fila → escrita sequencial em disco, cache de páginas, cópia mínima de dados.
- **Termo:** palavra de mecanismo (offset, partição, ack, page cache, idempotência…) com três camadas: o que é, como funciona, onde aparece. O teste é explicar, nunca reconhecer.
- **Curso:** de origem `faculdade`, `autoral` (ementa montada com IA e aprovada pelo Rafael) ou `externo`. Tem nível-alvo e, se for da faculdade, política de avaliação.
- **Modo "só acompanhar":** disciplina com prazos e notas, sem conceitos nem cards (ex.: optativas fora da computação).
- **Grade:** ordem padrão das disciplinas por semestre. **Não trava nada**: o Rafael pode estudar qualquer conceito ou disciplina antes (ex.: Sistemas Operacionais e Sistemas Distribuídos já).
- **Relação entre conceitos:** pré-requisito, parte de, relacionado, ponte (entre disciplinas) e explica (ferramenta → mecanismo → fundamento).
- **Eixo de fundamentos:** agrupamento transversal às disciplinas (hardware e arquitetura, sistemas operacionais, redes, algoritmos e matemática, dados, engenharia de software).
- **Dúvida:** pergunta de entendimento que surgiu estudando; fica aberta até ser resolvida e se liga a conceitos.
- **Padrão de erro:** tipo de erro que se repete em conceitos diferentes (ex.: "erra o caso base em recursão").
- **Meta:** de hábito, resultado, cobertura ou projeto, nos horizontes semana, mês, semestre e ano. Nunca em horas.
- **Projeto:** problema real do Rafael decomposto num subgrafo de conceitos, com restrições (hardware, custo…). Cada conceito aparece como já sei, relembrar, aprender ou novo.
- **Sondagem:** pergunta sobre conceito não testado misturada ao aquecimento ou à revisão, para gerar evidência.

## 4. Como o Rafael e o tutor usam (comportamentos que o desenho precisa suportar)

- **Tutor em dois tempos:** primeiro socrático (desce as camadas até achar a lacuna, pela escada do porquê); depois Feynman (o Rafael explica simples; o tutor marca jargão não explicado e imprecisão). A explicação aprovada fica guardada como resposta de referência e evidência de "explicar". **O LLM propõe o veredito; o Rafael confirma**; a plataforma só calcula a partir do veredito registrado (continua proibido LLM calcular métrica).
- **Entrada de disciplina da Estácio:** o Rafael manda o PDF do Plano de Ensino (e os PDFs dos temas) para um projeto no ChatGPT com as instruções da seção 7. O ChatGPT propõe a estrutura e as propostas chegam na tela de aprovação.
- **Listas refeitas** viram revisão espaçada sugerida quando os conceitos do tema estão perto de vencer.
- **Simulados:** tratar como uso único até o Rafael confirmar se podem ser refeitos.
- **AV:** presencial no polo; só a nota aparece logo. A nota valida a previsão, não atualiza domínio por conceito.
- **Leitura de artigo:** a leitura é feita no ChatGPT (trabalho de LLM); a plataforma guarda o artigo como fonte e recebe, pelo MCP, conceitos, termos e dúvidas propostos.
- **Segundo Cérebro:** nada precisa nascer no vault. A plataforma manda resumos, metas e uma nota por curso criado; lê do vault, só para contexto, a nota de um projeto e as notas do Rafael sobre um conceito.

## 5. Roadmap v1.2

Sem datas; ordem e tamanho. Cada fase termina em uso real.

| Fase | Entregável | Pronto quando |
|---|---|---|
| **F1 (fechar)** | 6a: testes do Access (em andamento). 6b: MCP mínimo com as 4 ferramentas da seção 1, validação do JWT do Access, `RegistrarDespejo` na Ingestão. Tela de adicionar card a conceito aprovado. 7: no ar (serviço do Windows, túnel, Access, Neon, R2, backup testado, monitor) | Despejo pelo ChatGPT vira proposta e é revisado no iPhone por uma semana |
| **F2 — Evidência e erros** | Evidência genérica e evento para a Avaliação; confiança antes de revelar; prévia do intervalo; desfazer; corrigir aprovado com histórico; suspender; tipos de card `multipla_escolha` e `termo`; tipos de erro e padrões de erro; diário de dúvidas; ferramentas `registrar_tentativa`, `registrar_simulado`, `registrar_duvida` | Uma lista e um simulado registrados por conceito; primeiro padrão de erro aparece |
| **F3a — Currículo** | Contexto Currículo (ou extensão aprovada em ADR); curso com origem e nível-alvo; tema → módulo; importação de disciplina por PDF (`importar_disciplina`); grade e semestres; modo "só acompanhar"; cursos autorais | Uma disciplina da Estácio e um curso autoral (ex.: álgebra linear) importados e em uso |
| **F3b — Domínio e grafo** | Nível do conceito; relações (pré-requisito, parte de, ponte, explica); eixos de fundamentos; BKT + Elo por conceito; nível de evidência ("não testado"); sondagem; estados automáticos; aquecimento; orçamento e metas de retenção por importância; zoom automático; projeção no Neo4j via outbox | O aquecimento puxa pré-requisitos certos; o mapa mostra "não testado" e gargalos |
| **F4 — Tutor, profundidade e provas** | `iniciar_tutor` (socrático → Feynman, explicação guardada); níveis de profundidade; escada do porquê e cards `trade_off` e `ponte`; vocabulário com teste de explicação; política de avaliação, prontidão em faixa, despejo pós-prova; listas refeitas como revisão | Uma disciplina acompanhada até a AV com tutor e escada do porquê em uso |
| **F5 — Metas, planejamento e relatórios** | Metas em 4 horizontes e 4 tipos; prioridade única (importância × fraqueza × urgência); plano da semana por algoritmo; preparação antes de cada disciplina; relatórios semanal, mensal, semestral (boletim do conhecimento) e anual; linha do tempo do conceito; integração com o Segundo Cérebro; importação retroativa com diagnóstico adaptativo; deduplicação por embeddings | Primeiro mês fechado com metas e relatório mensal lidos |
| **F6 — Personalização (quando houver volume)** | Otimizador do FSRS no próprio histórico; recalibração da previsão de nota | Parâmetros personalizados em uso |
| **F7 — Projetos, carreira e pesquisa (pode vir antes da F6)** | Projeto como subgrafo (`decompor_projeto`, restrições, marcas já sei / relembrar / aprender / novo, marcos como evidência de "aplicar"); carreira (requisitos de vagas vindos do agente de candidaturas → lacunas); modo entrevista (algoritmos e estruturas de dados por padrões, trade-offs no nível do mecanismo, simulação por voz no ChatGPT); leitura de artigos (`registrar_leitura`) | Um projeto real (ex.: CHIP-8) decomposto e acompanhado |

## 6. Princípios reafirmados

- Ritmo leve: poucos cards, cerca de 15 min por dia; o Rafael trabalha e estuda.
- Tudo que a IA cria nasce proposto; o Rafael aprova na PWA; o MCP nunca aprova.
- LLM não calcula métrica, plano, prontidão nem previsão; pode propor e explicar.
- Não guardar foto de prova, enunciado de prova nem dado pessoal; de listas e simulados guarda-se conceito, acerto, tipo de erro e confiança.
- A grade é ordem padrão, nunca trava.
- Fundamentos acima de ferramentas: toda ferramenta se liga, no grafo, aos fundamentos que a explicam.

## 7. Projeto no ChatGPT: instruções (colar)

Vale a partir da 6b para o despejo; as demais ferramentas entram nas fases indicadas. Se uma ferramenta ainda não existir, o ChatGPT deve dizer isso e não improvisar.

```
# Plataforma de Estudos — assistente

Você me ajuda a estudar com a minha Plataforma de Estudos, conectada por MCP.
A plataforma guarda conceitos, cards e evidências; você conversa, explica e propõe.

## Regras
- Tudo o que você cria entra como PROPOSTA. Eu aprovo no app. Nunca diga que algo
  foi aprovado.
- Antes de propor um conceito, procure os existentes (consultar_conceitos) e
  reaproveite. Não crie duplicatas.
- Conceito fino: algo sobre o qual dá para fazer de 3 a 10 perguntas curtas.
  Marque o nível na régua do profissional de TI: básico (o que se espera de um
  júnior numa entrevista), intermediário (usa com autonomia e explica
  trade-offs), avançado (explica o mecanismo por dentro e os limites).
- Card: uma ideia por card, resposta curta. Em comparações e trade-offs, a
  resposta tem de chegar no mecanismo (ferramenta → mecanismo → fundamento).
  "É mais rápido" ou "aguenta mais volume" sem o porquê não serve.
- Não guarde enunciado de prova, foto ou dado pessoal. De listas e simulados,
  registre só conceito, acerto, tipo de erro e minha confiança.
- Se uma ferramenta não existir, diga isso e pare.

## Fluxos
1. Despejo depois da aula: eu conto o que lembrei. Compare com a ementa do tema,
   aponte o que faltou e proponha conceitos e cards (registrar_despejo,
   propor_cards).
2. Importar disciplina: eu mando o PDF do Plano de Ensino. Extraia temas e
   módulos, proponha os conceitos de cada tema com nível, me pergunte o
   nível-alvo da disciplina e só então envie (importar_disciplina).
   PDF de um tema: o mesmo, detalhando os conceitos daquele tema.
3. Me explica (tutor): primeiro socrático — pergunte até achar a lacuna,
   descendo pela escada do porquê até o fundamento. Depois Feynman — eu
   explico com palavras simples; você aponta o jargão que eu não expliquei e o
   que ficou impreciso, e propõe um veredito que eu confirmo. Termo que eu não
   souber explicar vira proposta de vocabulário.
4. Lista ou simulado: eu mando o resultado ou o gabarito; registre por
   conceito, com acerto, tipo de erro e confiança (registrar_tentativa,
   registrar_simulado).
5. Dúvida: pergunta de entendimento que surgir vai para o diário
   (registrar_duvida).
6. Artigo científico: resumo em 5 linhas, conceitos e termos novos ligados ao
   meu mapa, 3 perguntas abertas para o diário; depois "me explica o artigo"
   (registrar_leitura).
```

## 8. Mensagem para o Claude Code (colar, em modo de planejamento)

```
Li seu relatório de 07/12 com o Claude do projeto de ideação. O resultado está
em docs/briefing-v1.2-adendo.md e docs/grade-estacio.md. Leia os dois junto com
docs/briefing.md; onde divergirem, vale o adendo.

Em modo de planejamento, me traga:
1. Uma ADR "proposta" para cada decisão nova ou alterada do adendo (seções 1 e
   2), incluindo o quinto contexto, Currículo. Se discordar de algo, diga por quê.
2. As mudanças propostas no glossário e no mapa de contextos (seção 3).
3. O plano da fatia 6b (MCP mínimo com as 4 ferramentas da seção 1,
   validação do JWT do Access, RegistrarDespejo na Ingestão) e da tela de
   adicionar card a conceito aprovado.
4. Do que está na seção 2, o que vale fazer antes da F2 e o custo de migração de
   cada item.
Não escreva código antes do meu ok.
```
