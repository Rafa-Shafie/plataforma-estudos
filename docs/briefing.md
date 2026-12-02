# Briefing de Handoff — Plataforma de Estudos (v1.1)

> Origem: conversa de maturação no Projetos Pessoais (01/12/2026).
> **v1.1 em 01/12/2026:** previsão da nota sempre como faixa; previsão × nota real registradas; recalibração depois de algumas provas; simulado ganha peso se prever melhor; se a previsão continuar ruim, a plataforma mostra só o que reforçar (seção 5.6).
> **Sem datas de gate:** o Rafael define o ritmo e as metas enquanto faz; este documento fixa só ordem, tamanho e decisões.
> Status: ideia madura, pronta para abrir o projeto dedicado. Nome a definir. Como abrir: `handoff-plataforma-estudos.md`.
> Whiteboard: https://claude.ai/artifact/8dEuriHAszsAJ6iktfq915

## 0. Decisões, premissas e pendências (ler primeiro)

| Item | Estado |
|---|---|
| **Tipo de projeto** | **Decidido.** Ferramenta pessoal de uso real e contínuo (como Cifra, agente de candidaturas e agregador de saúde), **usuário único**. Entra no roadmap **antes da Liga Familiar**. Multiusuário só se um dia valer a pena |
| **Papel do Rafael** | **Decidido.** O Claude Code constrói; o Rafael orienta, aprova planos e ADRs e usa. Não escreve código. As decisões de domínio são dele |
| **Princípio 1: ciência embutida** | **Decidido.** A plataforma funciona para quem não conhece nenhuma técnica de estudo; cada técnica é o jeito normal de usar. O Rafael quer aprender as técnicas também, então cada momento tem um "por que isso?" opcional e os relatórios provam o efeito com os dados dele |
| **O que medir** | **Decidido.** Desempenho em recuperação (acertos, retenção, domínio, calibração). **Tempo estudado não é métrica** |
| **Interfaces** | **Decidido.** PWA (celular e notebook) para o rápido e repetitivo; ChatGPT (preferido, para poupar o limite do Claude) ou Claude, via MCP, para o que pede conversa ou visão |
| **Hospedagem** | **Decidido: opção A.** API no notebook como serviço do Windows + Cloudflare Tunnel e Access; Postgres no Neon; Neo4j no AuraDB Free; backup diário no R2. Migra para a VPS da Cifra (opção C) quando ela existir. Oracle Always Free descartada (limites cortados sem aviso em 2026 e recolhe instâncias ociosas) |
| **Bancos** | **Decidido.** Postgres é a fonte da verdade (com pgvector). Neo4j é **projeção do grafo, reconstruível**, alimentada por outbox. Aprender Neo4j sem arriscar dado |
| **Granularidade** | **Decidido.** Conceitos finos (ex.: "rotação em AVL") agrupados em áreas ("Árvores"); métricas no fino, exibição somada por área. Nós finos nunca são apagados |
| **Zoom automático na revisão** | **Decidido.** Conceito ativo revisa cards finos; em manutenção, uma pergunta integradora por área; errou, desce para os finos |
| **Estados do conceito** | **Decidido.** Ativo, manutenção e dormente, trocados automaticamente; o Rafael pode corrigir. O aquecimento reativa o dormente na hora certa |
| **Dívida de revisão** | **Decidido.** Aquecimento antes de estudar + trava leve (avisa, não bloqueia) + orçamento diário fixo + meta de retenção por importância (central ~90%, periférico ~80%) |
| **Plano da semana** | **Decidido.** Calculado pela plataforma por algoritmo, **sem LLM**. O assistente só lança na agenda, se o Rafael quiser |
| **Tutor** | **Decidido.** Roteiro do "me explica" (Feynman + socrático) servido pela plataforma (`iniciar_tutor`), igual no ChatGPT e no Claude |
| **Material da faculdade** | **Premissa.** App da faculdade com vídeos, textos e podcasts (sem slides); listas de exercícios por módulo; 2 simulados por disciplina. Entrada principal: **despejo depois da aula** |
| **Avaliação da faculdade** | **Premissa.** Prova com **prazo**, não com data. AV: 10 questões de múltipla escolha, vale 8. AVS: segunda chamada e substitutiva (substitui a AV se for maior). Nota da AV aparece logo após fazê-la; gabarito de AV e AVS só no fim do período. Simulados mostram o gabarito ao terminar e valem 2 pontos extras; listas de exercícios valem 2 pontos. Confirmar as regras de bônus |
| **Decisão "fazer ou não a AVS"** | **Descartada como funcionalidade.** Como a AVS só substitui se for maior, a regra é trivial: fazer sempre que não gabaritou e houver tempo |
| **Previsão da nota** | **Decidido (v1.1).** Sempre uma faixa, nunca um número. Previsão × nota real ficam registradas; recalibração depois de 4 a 6 provas; se a previsão continuar ruim, a plataforma mostra só o que reforçar. A nota não atualiza o domínio por conceito |
| **Arquitetura** | **Decidido.** Monólito modular, núcleo hexagonal, DDD em 4 contextos, SOLID onde troca algoritmo, camadas verificadas no CI |
| **Linguagem** | **Decidido.** Python ponta a ponta no back-end (bibliotecas de FSRS e de knowledge tracing existem em Python) |
| Nome | Aberto |

## 1. Nome e pitch

**Plataforma de Estudos** (nome a definir). Um sistema pessoal que mede o conhecimento do Rafael ao longo da vida, como um grafo de conceitos, e o faz estudar com as técnicas mais bem fundamentadas da ciência da aprendizagem sem que ele precise conhecê-las.

## 2. Problema e motivação

- O estudo hoje é guiado por sensação: não há medida de quanto se sabe de cada conceito, nem de quanto se esquece com o tempo.
- O que se aprende em faculdade, Alura, Udemy, Full Cycle e YouTube fica em ilhas: o mesmo conceito aparece em vários lugares e nada o liga.
- Releitura e "horas estudadas" dão sensação de progresso sem resultado; as técnicas que funcionam (testar-se e espaçar) exigem disciplina e conhecimento que a ferramenta pode embutir.
- **Objetivo:** acompanhar por anos, juntar o que já foi aprendido, achar gargalos, sugerir reforço, ligar conhecimentos por grafo e reportar por semana, mês e ano.

## 3. Objetivos de aprendizado

O foco é uso, não aprendizado de stack, mas o projeto exercita:

- **Desenvolvimento orquestrado por agente:** especificar, aprovar planos, usar testes e verificação de arquitetura como contrato para o Claude Code.
- **DDD e arquitetura hexagonal na prática**, incluindo saber onde *não* aplicar DDD tático.
- **Neo4j e modelagem em grafo**, como projeção de leitura (CQRS leve) com outbox.
- **Ciência da aprendizagem como algoritmo:** FSRS, Knowledge Tracing (BKT) e rating Elo, calibração (Brier score), Teoria dos Espaços de Conhecimento.
- **Servidor MCP em Python** consumido por ChatGPT e Claude.
- **Treinar modelos com dados reais próprios:** otimizar os parâmetros do FSRS no próprio histórico e recalibrar a previsão de nota com as provas reais (F6).

## 4. Stack escolhida

| Peça | Escolha | Por quê / trade-off |
|---|---|---|
| Back-end | Python + FastAPI | Bibliotecas de FSRS e de knowledge tracing já existem; o Claude Code é fluente |
| MCP | SDK oficial de MCP em Python (Streamable HTTP), com autenticação | Mesmo núcleo para ChatGPT e Claude |
| Agendamento | Biblioteca FSRS em Python, atrás de uma porta | Estado da arte em revisão espaçada; trocável |
| Domínio por conceito | BKT (por conceito) + rating Elo (dificuldade dos itens), atrás de uma porta | TRI clássica precisa de muitos alunos; com um usuário só, Elo é o substituto honesto |
| Fonte da verdade | Postgres no Neon (free) + pgvector | Um banco para cards, tentativas e grafo; consultas recursivas bastam para milhares de conceitos |
| Grafo de leitura | Neo4j AuraDB Free (Neo4j em Docker no desenvolvimento) | Cypher e algoritmos de grafo para gargalos e visualização; reconstruível, então pausa e falta de backup do plano grátis não importam |
| Persistência | SQLAlchemy + Alembic | Migrações versionadas |
| Front | PWA feita pelo Claude Code (sugestão: React + Vite com plugin de PWA; decidir na F1) | Instalável no iPhone e no Chrome do notebook |
| Testes | pytest, Hypothesis (propriedades do agendador), Testcontainers (Postgres e Neo4j) | Domínio testado sem banco; adaptadores com banco real |
| Qualidade | ruff, mypy, **import-linter** no CI | Barra o build se uma camada importar o que não pode |
| CI | GitHub Actions | Lint, tipos, camadas, testes |
| Operação | API como serviço do Windows (WinSW ou NSSM), `cloudflared` como serviço, Cloudflare Access, backup diário (`pg_dump`) no R2, monitor de disponibilidade grátis (ex.: UptimeRobot) | Custo zero; volta sozinho depois de reiniciar |
| Embeddings (deduplicação de conceitos) | Porta com adaptador a decidir na F5 (Ollama local com `bge-m3` ou API) | Reaproveita o aprendizado do spike do Segundo Cérebro |

**Descartado:** microsserviços (custo sem benefício para um usuário); Neo4j como fonte da verdade; LLM calculando métricas ou planos; chat próprio (o ChatGPT e o Claude já são a interface de conversa); Oracle Always Free; planejador de rotina adiantado; funcionalidade de decidir se faz a AVS.

## 5. Arquitetura em alto nível

### 5.1 Visão geral

```
PWA (celular/notebook) ─┐                        ┌─▶ Postgres (Neon) — fonte da verdade
                        ├─▶ Cloudflare Tunnel ─▶ API + MCP (notebook) ─┼─▶ Neo4j (AuraDB) — projeção via outbox
ChatGPT / Claude (MCP) ─┘     + Access            │                     └─▶ Segundo Cérebro — resumo semanal
                                                  └─ backup diário → R2
```

Monólito modular. PWA (REST) e MCP são **duas portas de entrada para os mesmos casos de uso**.

### 5.2 Contextos delimitados (DDD)

| Contexto | Responsabilidade | Modelo |
|---|---|---|
| **Conhecimento** | Conceitos, áreas, pré-requisitos e outras relações (o grafo); estados (ativo, manutenção, dormente) | DDD tático: agregado `Conceito` com invariantes de estado; eventos `ConceitoMudouDeEstado`, `ConceitoReativado` |
| **Prática** | Cards e agenda FSRS, sessões (aquecimento, orçamento, intercalação), tentativas (listas, simulados, fotos) com tipo de erro e confiança, plano da semana | DDD tático: agregados `Card`, `Sessao`, `Tentativa`; eventos `RevisaoRegistrada`, `TentativaRegistrada` |
| **Avaliação** | Domínio por conceito, calibração, gargalos, prontidão e previsão de nota, relatórios; **política de avaliação** por curso (prazo, AV/AVS, simulados, bônus) | Lado de leitura, consultas diretas (CQRS leve), sem agregados. Política de avaliação como estratégia por instituição |
| **Ingestão** | Cursos, materiais (vídeo, texto, podcast, lista, simulado), ementa → conceitos propostos, despejo pós-aula, importação retroativa, deduplicação | Pipeline com aprovação humana dos conceitos propostos |

Eventos de domínio ligam os contextos em processo. A projeção para o Neo4j sai por **outbox** (nunca diverge do Postgres). Linguagem ubíqua em português.

### 5.3 Portas e adaptadores

- **Entrada:** REST (PWA), MCP, tarefas agendadas.
- **Saída:** repositórios (Postgres), `ProjecaoDoGrafo` (Neo4j), `Agendador` (FSRS), `EstimadorDeDominio` (BKT/Elo), `PrevisorDeNota`, `ProvedorDeEmbeddings`, `Relogio`, `Notificador`.

### 5.4 Ferramentas MCP (primeira versão)

`registrar_despejo` (o que lembrou da aula → lacunas e cards propostos), `criar_cards`, `registrar_tentativa` (questão, conceito, acerto, tipo de erro, confiança), `registrar_simulado` (gabarito → tentativas), `registrar_nota` (nota da AV/AVS e despejo pós-prova), `iniciar_tutor` (roteiro Feynman + socrático + fraquezas atuais), `consultar_fraquezas`, `plano_da_semana`, `status_do_curso`.

### 5.5 Ciclo do conceito e da revisão

- **Aquecimento:** ao iniciar uma sessão num assunto, 3 a 5 minutos de recuperação dos pré-requisitos no grafo (espaçamento + recuperação + intercalação de uma vez).
- **Trava leve:** pré-requisito fraco gera aviso e sugestão de reforço; nunca bloqueia.
- **Orçamento diário:** teto fixo; a plataforma escolhe as revisões de maior valor (perto de esquecer × importância no grafo) e só libera cards novos se a carga prevista couber.
- **Estados:** o que é pré-requisito do que se estuda agora fica ativo; o resto desce para manutenção ou dormente; o aquecimento reativa.
- **Gargalo:** conceito com domínio baixo e muitos dependentes no grafo. Erro em conceito avançado levanta suspeita sobre os pré-requisitos.
- **Calibração:** confiança marcada antes de revelar a resposta; Brier score por área.

### 5.6 Fluxo de uma disciplina da faculdade

1. **Início:** ementa → conceitos propostos, ligados ao grafo existente → Rafael aprova.
2. **Depois de cada aula** (vídeo, texto ou podcast): despejo do que lembra no ChatGPT → lacunas contra a ementa → cards.
3. **Dia a dia:** PWA com aquecimento, cards do dia e confiança; listas registradas como tentativas (contam ponto e são a melhor prática).
4. **Simulados (únicos termômetros com gabarito no período):** o 1º no meio do caminho, como diagnóstico; o 2º perto do prazo, como checagem final. Gabarito → tentativas por conceito.
5. **Prova com prazo:** a prontidão (domínio ponderado pelo peso dos tópicos nas listas e simulados) sugere *a partir de quando* fazer a AV dentro do prazo. A sugestão é só sugestão: quem decide é o Rafael.
6. **Depois da AV:** registrar a nota e fazer um despejo de 2 minutos (questões em dúvida, assunto, confiança). Isso direciona o reforço para a AVS.
7. **Fim do período:** importar o gabarito de AV e AVS → calibração com atraso e atualização do domínio antes dos conceitos descerem para manutenção.

**Previsão da nota (v1.1):**

- **Sempre uma faixa** ("entre 5,6 e 7,2"), nunca um número. Com 10 questões de 0,8, a nota oscila naturalmente cerca de ±1,2 ponto mesmo com domínio fixo, e o chute na múltipla escolha acerta 20–25% por questão. Uma prova isolada não prova nada.
- **Previsão × nota real** de cada prova ficam registradas. Erro sistemático diagnostica a causa: previsão alta demais → cards mais fáceis que a prova (lembrar × aplicar com alternativas parecidas), tópicos da prova sem card, ou esquecimento entre a última revisão e a prova; previsão baixa demais → sorte no chute ou conhecimento de fora não registrado.
- **Recalibração** depois de 4 a 6 provas: uma correção simples aprendida dos dados do Rafael (atrás da porta `PrevisorDeNota`).
- **O simulado ganha peso** na prontidão se ele, sozinho, prever a nota melhor que o modelo.
- **Degradação elegante:** se a previsão seguir ruim, a plataforma deixa de sugerir "a partir de quando" e mostra só a lista do que reforçar.
- A nota **não** atualiza o domínio por conceito (é ruidosa e, sem gabarito, não diz qual conceito errou); ela é resultado do curso e validação do modelo.

### 5.7 Operação (opção A)

API como serviço do Windows ("Automático (início atrasado)", reinicia se cair); `cloudflared` como serviço; suspensão em "Nunca" na tomada e "Não fazer nada" ao fechar a tampa; horário ativo do Windows Update; backup diário pelo Agendador de Tarefas ("executar estando o usuário conectado ou não"); monitor externo avisa no celular se cair. Depois de reiniciar, tudo volta antes do login. Neo4j pausado (3 dias sem uso): a revisão segue funcionando (depende só do Postgres); as funções de grafo mostram "indisponível" até reativar. Scripts de instalação fazem parte da F1.

## 6. Roadmap em fases (cada fase é usável)

P pequeno, M médio. Pronto = em uso real, não só código.

| Fase | Entregável | Pronto quando | Aprendizado |
|---|---|---|---|
| **F0 — Fundação (P)** | CLAUDE.md (arquitetura, linguagem ubíqua, regras), ADRs das decisões da seção 0, modelo de domínio dos 4 contextos, esqueleto do monólito modular, CI com ruff, mypy, import-linter e pytest | O Rafael leu e aprovou; o CI barra violação de camada | Especificação para agente, DDD estratégico |
| **F1 — Revisão (MVP, M)** | `Card` + porta `Agendador` com FSRS; `ResponderCard`, `IniciarSessao`; REST; PWA mínima; MCP com `criar_cards` e `registrar_despejo`; scripts de serviço do Windows, túnel, Access e backup | Revisou todo dia por uma semana | FSRS, hexagonal, MCP |
| **F2 — Caderno de erros (P)** | `Tentativa` (listas, simulados, fotos), tipos de erro, confiança antes da resposta, `registrar_simulado` | Uma lista e um simulado registrados por conceito | Modelagem de evidência |
| **F3 — Domínio e gargalos (M)** | BKT/Elo por conceito; grafo de pré-requisitos; projeção no Neo4j via outbox; aquecimento; estados automáticos; orçamento e metas por importância; zoom automático | O aquecimento puxa os pré-requisitos certos; gargalos aparecem | Knowledge tracing, Neo4j, outbox, CQRS leve |
| **F4 — Tutor e provas (P)** | `iniciar_tutor`; intercalação; política de avaliação por curso (prazo, AV/AVS, simulados, bônus); prontidão dentro do prazo e previsão de nota em faixa; `registrar_nota` e despejo pós-prova | Uma disciplina acompanhada até a AV | Estratégia por política, prontidão |
| **F5 — Relatórios e passado (M)** | Relatórios semanal, mensal e anual (com o "por que isso?" e descobertas tiradas dos dados); plano da semana por algoritmo; resumo semanal no Segundo Cérebro; importação retroativa (semestres 1–4, cursos feitos) com diagnóstico adaptativo; deduplicação por embeddings | O passado está no grafo e o relatório semanal é lido | Otimização simples, embeddings, diagnóstico adaptativo |
| **F6 — Personalização (P, quando houver volume)** | Otimizador do FSRS no próprio histórico; recalibração da previsão de nota (depois de 4 a 6 provas) e peso do simulado; comparação antes × depois | Parâmetros personalizados em uso | Treinar modelos com dados reais |

## 7. Decisões técnicas e trade-offs (pontos de entrevista)

1. **Monólito modular, não microsserviços:** um usuário, um deploy; módulos com fronteiras claras permitem separar depois, se um dia fizer sentido.
2. **Hexagonal com duas portas de entrada (PWA e MCP):** a interface conversacional é só mais um adaptador; a regra mora no núcleo.
3. **DDD tático só onde moram as regras** (Conhecimento e Prática); Avaliação é leitura com CQRS leve.
4. **Postgres como verdade, Neo4j como projeção reconstruível via outbox:** aproveita o grafo sem dupla escrita nem risco de dado.
5. **Algoritmos atrás de portas:** FSRS ou outro agendador, BKT ou Elo, previsor de nota, todos trocáveis sem mexer no resto (aberto/fechado e inversão de dependência reais).
6. **LLM nunca calcula métrica nem plano:** o determinístico fica no código; o LLM conversa, corrige e propõe.
7. **Elo em vez de TRI:** TRI exige muitos respondentes por item; com um usuário só, não se sustenta.
8. **Métrica de recuperação, não de tempo:** baseada na literatura (prática de testes e prática distribuída são as técnicas de maior utilidade).
9. **Dívida de revisão como problema de produto:** orçamento, metas por importância, estados e aquecimento no lugar de uma fila infinita.
10. **Arquitetura garantida por ferramenta:** import-linter no CI, porque quem escreve o código é um agente.
11. **Custo zero com plano de saída:** tiers grátis hoje, tudo em Docker e Postgres como verdade, migração simples para a VPS da Cifra.
12. **Nota de prova tratada como dado ruidoso:** valida o modelo, não reescreve o domínio por conceito.
13. **Previsão honesta sobre a incerteza:** faixa em vez de número, validação contra a nota real, recalibração com dados próprios e degradação elegante quando o modelo não acerta.

## 8. Requisitos não funcionais

- **Acesso:** Cloudflare Access na PWA e autenticação no MCP; nada exposto sem login.
- **Durabilidade (dados de uma vida):** backup diário no R2 com restauração **testada**; exportação completa em JSON/CSV a qualquer momento; Neo4j reconstruível do Postgres.
- **Privacidade:** dados de estudo não são sensíveis, mas fotos de prova e enunciados ficam fora do armazenamento; guarda-se conceito, acerto, tipo de erro e confiança. Nada de dados pessoais além do necessário.
- **Custo:** zero recorrente (Neon, AuraDB Free, R2, Cloudflare). Tokens: o plano da semana e as métricas não usam LLM; o estudo conversacional vai preferencialmente pelo ChatGPT.
- **Leveza no notebook:** API nativa como serviço (centenas de MB); Docker só no desenvolvimento.
- **Latência:** responder um card deve parecer instantâneo; medir incluindo o despertar do Neon.
- **Testes:** domínio sem banco; propriedades do agendador (ex.: intervalo cresce com acerto); adaptadores com Testcontainers; contrato das ferramentas MCP.

## 9. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Registrar dá trabalho e o hábito morre | Um toque por card na PWA; despejo por voz no ChatGPT; nada obrigatório além da revisão do dia |
| Dívida de revisão em anos de uso | Orçamento, metas por importância, estados automáticos, zoom automático |
| Poucos dados no começo | Métricas mostram "dados insuficientes" em vez de números enganosos |
| Previsão da nota errar | Faixa em vez de número; previsão × real registradas; recalibração depois de 4 a 6 provas; simulado ganha peso se prever melhor; se seguir ruim, mostra só o que reforçar |
| Card ou correção errada gerada por IA | Rafael aprova conceitos e cards propostos; botão de contestar correção |
| Toca de coelho científica | Um modelo por métrica; comparações só na F6 |
| Agente degradar a arquitetura | import-linter, ADRs, testes de domínio, planos aprovados antes de codar |
| Planos grátis mudarem | Postgres como verdade com backup; Neo4j reconstruível; migração para a VPS da Cifra |
| Notebook fora do ar | Monitor avisa; nada se perde (dados na nuvem); opção C no futuro |
| Goodhart (otimizar a métrica, não o saber) | Métricas de recuperação, calibração e validação contra notas reais |
| Escopo crescer (projeto "para a vida") | Fases fechadas com critério de uso; extras vão para a trilha depois da F6 |

## 10. Encaixe no roadmap

- Entra **antes da Liga Familiar**, sem datas: ordem e tamanho apenas.
- **Segundo Cérebro:** recebe só o estável (ementas, conceitos-chave) e o resumo semanal; eventos de estudo ficam no Postgres da plataforma (o vault é base de referência, não diário — ADR 0007).
- **Planejador de rotina:** não foi adiantado; quando vier, consome o MCP da plataforma (carga prevista, plano da semana).
- **Mega projeto da faculdade:** não muda; segue em espera.
- **Cifra:** a VPS dela é o destino futuro (opção C).

## 11. Definição de Pronto aplicada

Ferramenta pessoal: testes, CI, ADRs curtos e README com execução. Empacotamento de portfólio é opcional: demo com dados sintéticos e GIF, nunca os dados reais.

## 12. Perguntas em aberto

1. Nome do projeto.
2. Front da PWA: React + Vite ou alternativa mais simples (decidir na F1).
3. Provedor de embeddings para deduplicação (local ou API; F5).
4. Políticas de avaliação de cursos fora da faculdade (Alura, Udemy, Full Cycle): provavelmente "sem prova".
5. Valores iniciais do orçamento diário e das metas de retenção (calibrar com uso).
6. Formato de importação do gabarito de AV/AVS no fim do período (print para o ChatGPT?).
7. Confirmar as regras de bônus (simulados +2, listas +2) e se há limite de pontuação.
