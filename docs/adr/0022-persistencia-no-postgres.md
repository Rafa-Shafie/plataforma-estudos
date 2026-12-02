# 0022 — Persistência no Postgres

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seções 4 e 8; ADRs 0003, 0005 e 0006

## Contexto
O Postgres é a fonte da verdade (ADR 0006) e os contextos são isolados entre si (ADR 0005). A fatia 3 da F1 precisa guardar conceitos, cards e revisões, e deixar pronto o outbox que alimenta o Neo4j na F3.

## Decisão
- **SQLAlchemy 2 (ORM) com `psycopg` 3 e Alembic.** Os modelos de tabela ficam em `adaptadores/saida/modelos.py` de cada contexto e são só "linhas": o repositório converte entre linha e agregado. O domínio não conhece SQLAlchemy.
- **Um esquema do Postgres por contexto:** `conhecimento`, `pratica` e `plataforma` (o outbox). **Sem chave estrangeira entre esquemas**, para um contexto poder ser separado depois; a coerência é dos casos de uso.
- **A transação é de quem chama o caso de uso** (rota REST, ferramenta MCP, tarefa agendada), com `with fabrica.begin() as sessao:`. Repositórios e outbox só usam a sessão recebida e nunca dão `commit`: o que um caso de uso grava entra ou sai junto.
- **Outbox na mesma transação (ADR 0006):** `PublicadorNoOutbox` grava cada evento na tabela `plataforma.outbox` (tipo, instante, dados em JSON, `publicado_em` vazio). O consumidor que atualiza o Neo4j chega na F3.
- **Integridade também no banco:** `CHECK` nas situações e notas, e na regra de que a agenda do card ou está inteira ou ausente. Instantes em `timestamptz`, ids em `uuid`, conteúdo do card em `jsonb` com o `tipo` ao lado (um tipo novo de card não muda a tabela).
- **Migrações do Alembic** em `migracoes/`, escritas à mão e revisadas. A URL vem da variável `ESTUDOS_BANCO_URL`.
- **Banco de desenvolvimento:** `docker-compose.yml` com `pgvector/pgvector:pg17`, preso ao localhost. A extensão `vector` só é criada na migração que precisar dela (F5).

## Testes
- O **contrato de cada repositório** (`tests/*/contrato_repositorios.py`) roda contra o fake e contra o Postgres: os dois precisam se comportar igual, então o fake dos testes de casos de uso é de confiança.
- Testes de integração (marcador `integracao`) usam um Postgres descartável via **Testcontainers**, com as migrações aplicadas. Um teste compara o banco migrado com os modelos do código, e falha se os dois divergirem.
- No CI, a etapa de integração roda no mesmo job que o resto (`scripts/ci.py --integracao`), então a proteção da `main` já a exige. Localmente ela é opcional, porque precisa do Docker.

## Consequências
- Mudar uma tabela exige uma migração nova e o teste de divergência acusa quem esquecer.
- Os nomes das tabelas e dos tipos de evento no outbox viram contrato com o consumidor da F3.
- O Neon "dorme" quando ocioso: o engine usa `pool_pre_ping` para descartar conexões velhas. O tempo de despertar será medido na fatia 7.
