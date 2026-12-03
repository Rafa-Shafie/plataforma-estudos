# 0023 — API REST (FastAPI)

- **Status:** Aceita (2026-12-03) · **Data:** 2026-12-02 · **Origem:** ADR 0010 (REST e MCP são portas para os mesmos casos de uso), ADR 0017 (PWA) e ADR 0019 (aprovação)

## Contexto
A PWA da F1 (fatia 5) revisa cards e aprova o que a IA propõe; o MCP (fatia 6) chama os mesmos casos de uso. A fatia 4 entrega a API REST que a PWA vai usar, ainda rodando só no notebook.

## Decisão
- **Rotas** moram em `adaptadores/entrada/rest.py` de cada contexto (Conhecimento e Prática) e só traduzem HTTP para o caso de uso e de volta. A raiz de composição (`plataforma`) liga os casos de uso ao banco e monta o `FastAPI`. Tudo sob o prefixo `/api`.
- **Endpoints da F1:**
  - Revisar: `GET /api/sessao` (cards do dia) e `POST /api/cards/{id}/resposta` (nota: `errei`, `dificil`, `bom` ou `facil`; devolve `vence_em`).
  - Aprovar: `GET /api/conceitos?situacao=` e `GET /api/cards?situacao=` (a situação é obrigatória; conceito: `proposto`, `aprovado` ou `descartado`; card: `proposto`, `ativo` ou `descartado`); `POST .../aprovar` e `POST .../descartar` para conceitos e cards.
  - Criar: `POST /api/conceitos` e `POST /api/conceitos/{id}/cards`, com origem `manual`. O que o Rafael cria também nasce *proposto* e precisa ser aprovado (ADR 0019).
  - `GET /api/saude`.
- **Uma transação por requisição.** A rota abre `with transacao() as casos:` e usa os casos de uso lá dentro; sai sem erro, confirma; sai com erro, desfaz tudo (ADR 0022). O commit não fica em dependência do FastAPI, para uma falha ao confirmar nunca virar resposta de sucesso.
- **Erros** viram um corpo único, `{"erro": "<nome_da_regra>", "mensagem": "<texto em português>"}`: não encontrado → 404; situação que não permite a mudança (conceito não aprovado, card já decidido) → 409; conteúdo inválido (nome ou frente vazios) e pedido malformado → 422. Qualquer outro erro é 500 sem detalhes internos. Cada `rest.py` declara só a tabela "erro → status"; a plataforma monta as respostas.
- **Sem login nesta fatia.** A API escuta apenas em `127.0.0.1`. O login real (Cloudflare Access, com a API validando o token) entra na fatia 7, junto do domínio; até lá nada é exposto.
- **Configuração por variáveis de ambiente**, com os valores das ADRs como padrão: `ESTUDOS_BANCO_URL` (obrigatória), `ESTUDOS_LIMITE_DE_NOVOS` (10), `ESTUDOS_FUSO` (`America/Sao_Paulo`), `ESTUDOS_VIRADA_DO_DIA` (`03:00`) e `ESTUDOS_RETENCAO_DESEJADA` (`0.9`).
- **Contrato com o front (ADR 0017):** o esquema OpenAPI fica versionado em `docs/api/openapi.json`; um teste falha se a API mudar e o arquivo não. Regerar: `uv run python scripts/exportar_openapi.py`.
- **Editar uma proposta** fica para a fatia 5, com a tela (ADR 0019).

## Consequências
- A PWA e o MCP não duplicam regra: se uma regra muda, muda no caso de uso.
- Um erro novo de domínio ou de aplicação precisa entrar na tabela de erros do contexto; um teste acusa o esquecimento (senão ele viraria 500).
- Cada requisição abre uma transação própria; para um único usuário isso é suficiente. Se um dia houver rotas que demorem, a transação precisa ser revista.
- Enquanto não houver login, subir a API em outro endereço que não `127.0.0.1` é proibido.
