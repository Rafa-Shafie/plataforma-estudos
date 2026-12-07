"""Sobe a API no notebook, só em 127.0.0.1 (ADR 0023).

O endereço não é configurável: a API nunca escuta fora do próprio computador. Quem vem de fora
chega pelo túnel do Cloudflare e só entra com o login do Access (ADR 0028). Precisa de
`ESTUDOS_BANCO_URL`.

    uv run python scripts/servir.py
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

import uvicorn

ENDERECO = "127.0.0.1"


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Sobe a API local da Plataforma de Estudos.")
    parser.add_argument("--porta", type=int, default=8000)
    opcoes = parser.parse_args(argumentos)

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
