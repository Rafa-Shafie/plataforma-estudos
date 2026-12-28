# A imagem do Sabiá para o Cloud Run (ADR 0065): PWA, API e MCP num processo só.
# A mesma imagem faz a cópia diária (scripts/copiar.py) e as migrações (alembic).
# Nenhuma senha entra aqui: elas chegam na hora de rodar. O que pode entrar está em .dockerignore.

FROM node:24-trixie-slim AS pwa
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.13-python3.12-trixie-slim AS dependencias
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/ src/
RUN uv sync --frozen --no-dev && .venv/bin/python -m compileall -q src

FROM python:3.12-slim-trixie
# O pg_dump precisa ser da versão do banco (18), que o Debian ainda não traz.
ADD https://www.postgresql.org/media/keys/ACCC4CF8.asc /etc/apt/keyrings/postgresql.asc
RUN chmod 644 /etc/apt/keyrings/postgresql.asc \
    && apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && echo "deb [signed-by=/etc/apt/keyrings/postgresql.asc] https://apt.postgresql.org/pub/repos/apt trixie-pgdg main" \
        > /etc/apt/sources.list.d/postgresql.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client-18 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home sabia \
    # A imagem oficial vem sem isto, e o servidor demoraria mais para ligar.
    && python -m compileall -q /usr/local/lib/python3.12
WORKDIR /app
COPY --from=dependencias /app /app
COPY --from=pwa /app/web/dist web/dist
COPY alembic.ini ./
COPY migracoes/ migracoes/
COPY scripts/servir_na_nuvem.py scripts/copiar.py scripts/
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONUTF8=1 ESTUDOS_NUVEM=sim
USER sabia
CMD ["python", "scripts/servir_na_nuvem.py"]
