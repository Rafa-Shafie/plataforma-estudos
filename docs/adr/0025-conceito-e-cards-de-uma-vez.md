# 0025 — Decidir sobre o conceito e os cards dele de uma vez

- **Status:** Aceita (2026-12-05) · **Data:** 2026-12-04 · **Origem:** ADR 0005 (contratos entre contextos), ADR 0019 (aprovação) e ADR 0024 (PWA); decisões do Rafael na conversa de 2026-12-03

## Contexto
Na tela de aprovação (fatia 5b), o Rafael decide sobre um conceito e os cards dele juntos: "aprovar tudo", descartar o conceito, criar um conceito já com cards. O conceito é de Conhecimento e os cards são de Prática. Até aqui, Prática só **consultava** Conhecimento (`ConsultaDeConceitos`). Decidir os dois numa transação exige que um caso de uso mexa nos dois.

## Decisão
- **Conhecimento publica comandos** em `contratos`: `ComandosDeConceitos`, com `propor`, `aprovar` e `descartar`. Quem cumpre o contrato é a aplicação de Conhecimento, com os próprios casos de uso, então as regras dele valem igual, venha o pedido da rota ou de outro contexto. A ligação acontece em `plataforma`, como prevê o mapa de contextos (regra 4).
- **A consulta cresce:** `ConsultaDeConceitos` ganha `resumos` (nome, área e situação de vários conceitos) e `propostos`.
- **Os casos de uso que mexem no conceito e nos cards moram em Prática**, que já depende de Conhecimento; Conhecimento continua sem saber de cards. Todos rodam na transação da requisição: ou vale tudo, ou nada.
  - **Aprovar tudo** (`AprovarConceitoComCards`): aprova o conceito, se ainda proposto, e todos os cards propostos dele. Com o conceito já aprovado, aprova só os cards (ex.: cards novos para um conceito antigo).
  - **Descartar o conceito** (`DescartarConceitoComCards`): descarta o conceito proposto e, **junto, os cards propostos dele** (decisão do Rafael). Sem isso, esses cards ficariam presos na tela, porque card de conceito descartado nunca pode ser aprovado. A rota `POST /api/conceitos/{id}/descartar` passa a fazer isso. Conceito aprovado continua nunca descartado nem apagado (ADR 0011).
  - **Propor o conceito com os cards** (`ProporConceitoComCards`): o formulário "Novo conceito" da PWA (decisão do Rafael) e, na fatia 6, o MCP. Tudo nasce proposto, com origem `manual`.
  - **Listar as propostas** (`ListarPropostas`): cada conceito proposto e cada conceito com cards propostos, por nome. Serve à tela e, na fatia 6, ao MCP ("o que está esperando?").
- **Editar** conceito (nome e área) e card (frente e verso) só enquanto proposto, como decidido na ADR 0024. Rotas: `PUT /api/conceitos/{id}` e `PUT /api/cards/{id}`.
- **Novas rotas:** `GET /api/propostas`, `POST /api/propostas` e `POST /api/conceitos/{id}/aprovar-com-cards`.

## Consequências
- Prática passa a comandar Conhecimento, mas só pelo contrato: o import-linter continua garantindo que nenhum contexto importa `dominio`, `aplicacao` ou `adaptadores` do outro.
- Os erros de Conhecimento (ex.: conceito aprovado não pode ser descartado) sobem como estão e viram a mesma resposta HTTP de sempre.
- O mapa de contextos foi atualizado: Prática "lê e comanda" conceito.
- Ainda falta, para depois: adicionar card a um conceito já aprovado pela PWA (a API já aceita; o MCP da fatia 6 vai usar).
