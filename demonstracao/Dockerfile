# A receita da demonstração (ADR 0067). A de produção é o `Dockerfile` da raiz e não muda.

FROM node:24-trixie-slim AS pwa
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
# Muda só o texto da tela de início: aqui não há login.
RUN VITE_DEMONSTRACAO=sim npm run build

FROM ghcr.io/astral-sh/uv:0.13-python3.12-trixie-slim AS dependencias
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/ src/
RUN uv sync --frozen --no-dev

FROM python:3.12-slim-trixie
RUN useradd --create-home sabia
WORKDIR /app
COPY --from=dependencias /app /app
COPY --from=pwa /app/web/dist web/dist
COPY alembic.ini ./
COPY migracoes/ migracoes/
COPY demonstracao/ demonstracao/
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONUTF8=1
USER sabia
CMD ["python", "-m", "demonstracao.iniciar"]
