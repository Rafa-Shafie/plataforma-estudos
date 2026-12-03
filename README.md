# Plataforma de Estudos

Sistema pessoal que mede o conhecimento ao longo da vida, como um grafo de conceitos, e leva ao estudo com técnicas bem fundamentadas (recuperação e espaçamento). Usuário único. Nome a definir.

- **O que foi decidido:** [docs/briefing.md](docs/briefing.md) (seção 0 primeiro) e [docs/adr/](docs/adr/).
- **Regras para o agente que constrói:** [CLAUDE.md](CLAUDE.md).
- **Linguagem do domínio:** [docs/dominio/glossario.md](docs/dominio/glossario.md) e [docs/dominio/mapa-de-contextos.md](docs/dominio/mapa-de-contextos.md).

Fase atual: **F0 (Fundação)**. Esqueleto, regras e CI; sem regra de negócio.

## Como rodar

Requer [uv](https://docs.astral.sh/uv/) (instala o Python 3.12 do `.python-version`).

```
uv sync
uv run python scripts/ci.py
```

`scripts/ci.py` é a fonte única do CI (local e GitHub Actions): `ruff check`, `ruff format --check`, `mypy --strict`, `import-linter`, `pytest`. Para na primeira falha.

### Com o Postgres (Docker)

Os testes que usam um Postgres de verdade ficam fora do padrão, porque precisam do Docker rodando. O GitHub sempre os executa; na sua máquina:

```
uv run python scripts/ci.py --integracao
```

Para ter um banco de desenvolvimento (porta 5432, só no localhost) e criar as tabelas:

```
docker compose up -d banco
$env:ESTUDOS_BANCO_URL = "postgresql+psycopg://estudos:estudos@127.0.0.1:5432/estudos"
uv run alembic upgrade head
```

Use `127.0.0.1` e não `localhost` na URL: no Windows, `localhost` tenta o IPv6 primeiro e cada conexão demora cerca de 9 segundos. Se o terminal disser que o `uv` não existe, feche o VS Code por completo e abra de novo: um terminal só enxerga programas instalados antes de ele abrir.

### API local

Com o banco de desenvolvimento no ar e migrado (acima):

```
uv run python scripts/servir.py
```

A API escuta só no próprio computador (ainda não há login, ADR 0023). Abra **`http://127.0.0.1:8000/docs`**: a página lista as rotas e deixa experimentar cada uma (botão *Try it out*, depois *Execute*). O endereço sem `/docs` responde "Not Found" de propósito: a raiz fica para a PWA, na fatia 5.

Configuração por variáveis de ambiente (só a primeira é obrigatória):

| Variável | Padrão |
|---|---|
| `ESTUDOS_BANCO_URL` | (obrigatória) |
| `ESTUDOS_LIMITE_DE_NOVOS` | `10` cards novos por dia |
| `ESTUDOS_FUSO` | `America/Sao_Paulo` |
| `ESTUDOS_VIRADA_DO_DIA` | `03:00` |
| `ESTUDOS_RETENCAO_DESEJADA` | `0.9` |

Mudou uma rota ou um formato de resposta? Regere o esquema que o front usa (um teste falha se esquecer): `uv run python scripts/exportar_openapi.py`.

## Arquitetura em uma frase

Monólito modular com 4 contextos (Conhecimento, Prática, Avaliação, Ingestão), cada um em `dominio/`, `aplicacao/`, `adaptadores/` e `contratos/`. As dependências entre camadas e entre contextos são verificadas pelo `import-linter` (`.importlinter`), então um import proibido reprova o build.
