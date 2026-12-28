"""Sobe o Sabiá dentro do contêiner, no Cloud Run (ADR 0065).

O Cloud Run diz a porta em `PORT`. As senhas chegam como um arquivo `NOME=valor`, montado pelo
cofre do Google e dado em `--ambiente`. Aqui o servidor escuta em todos os endereços do
contêiner, e por isso liga sempre o modo nuvem: nenhum pedido entra sem o login do Access.

Com `--migrar`, aplica as migrações do banco e sai, sem subir o servidor: é o passo da publicação
que vem antes da troca de versão.

No notebook use `scripts/servir.py`.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    aplicar_arquivo_de_ambiente,
)
from estudos.plataforma.configuracao import VARIAVEL_DA_NUVEM

PORTA_PADRAO = 8080
RAIZ = Path(__file__).resolve().parents[1]


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Sobe o Sabiá no Cloud Run.")
    parser.add_argument("--ambiente", type=Path, help="arquivo com as senhas")
    parser.add_argument("--migrar", action="store_true", help="só aplica as migrações")
    opcoes = parser.parse_args(argumentos)
    # Antes do arquivo, que não muda o que já está definido: nada desliga o modo nuvem.
    os.environ[VARIAVEL_DA_NUVEM] = "sim"
    if opcoes.ambiente is not None:
        if not opcoes.ambiente.is_file():
            parser.error(f"arquivo de configuração não encontrado: {opcoes.ambiente}")
        try:
            aplicar_arquivo_de_ambiente(opcoes.ambiente)
        except ArquivoDeAmbienteInvalido as erro:
            parser.error(str(erro))

    if opcoes.migrar:
        alembic = Config(str(RAIZ / "alembic.ini"))
        alembic.set_main_option("script_location", str(RAIZ / "migracoes"))
        command.upgrade(alembic, "head")
        return 0

    uvicorn.run(
        "estudos.plataforma.api:criar_app_do_ambiente",
        factory=True,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", PORTA_PADRAO)),
        proxy_headers=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
