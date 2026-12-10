"""Sobe a API no notebook, só em 127.0.0.1 (ADR 0023).

O endereço não é configurável: a API nunca escuta fora do próprio computador. Quem vem de fora
chega pelo túnel do Cloudflare e só entra com o login do Access (ADR 0028). Precisa de
`ESTUDOS_BANCO_URL`, no ambiente ou num arquivo `NOME=valor` dado em `--ambiente` (ADR 0041).

    uv run python scripts/servir.py
    uv run python scripts/servir.py --ambiente C:\\Estudos\\config\\ambiente.env
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import uvicorn

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    aplicar_arquivo_de_ambiente,
)

ENDERECO = "127.0.0.1"


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Sobe a API local da Plataforma de Estudos.")
    parser.add_argument("--porta", type=int, default=8000)
    parser.add_argument(
        "--ambiente",
        type=Path,
        help="arquivo com a configuração, uma linha NOME=valor por variável",
    )
    opcoes = parser.parse_args(argumentos)

    if opcoes.ambiente is not None:
        if not opcoes.ambiente.is_file():
            parser.error(f"arquivo de configuração não encontrado: {opcoes.ambiente}")
        try:
            aplicar_arquivo_de_ambiente(opcoes.ambiente)
        except ArquivoDeAmbienteInvalido as erro:
            parser.error(str(erro))

    uvicorn.run(
        "estudos.plataforma.api:criar_app_do_ambiente",
        factory=True,
        host=ENDERECO,
        port=opcoes.porta,
    )
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv[1:]))
