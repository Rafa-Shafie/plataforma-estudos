"""Uma rodada do lembrete de revisão (ADR 0055).

    python scripts/lembrar.py [--log C:\\Estudos\\logs\\lembrete.log]

No registro vão só o que saiu (quantos aparelhos e cards) e o que deu errado.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from estudos.plataforma.conferidor import API_LOCAL
from estudos.plataforma.lembrador import LembreteFalhou, pedir_o_envio

registro = logging.getLogger("lembrete")


def _configurar_registro(arquivo: Path | None) -> None:
    saidas: list[logging.Handler] = []
    if arquivo is not None:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        saidas.append(logging.FileHandler(arquivo, encoding="utf-8"))
    # Com o pythonw (tarefa agendada) não existe saída de erro.
    if sys.stderr is not None:
        saidas.append(logging.StreamHandler())
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", handlers=saidas)
    registro.setLevel(logging.INFO)


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Manda o lembrete de revisão, se for a hora.")
    parser.add_argument("--api", default=API_LOCAL, help="endereço local do servidor")
    parser.add_argument("--log", type=Path, help="grava o que aconteceu neste arquivo")
    opcoes = parser.parse_args(argumentos)
    _configurar_registro(opcoes.log)

    try:
        rodada = pedir_o_envio(opcoes.api)
    except LembreteFalhou as erro:
        registro.error("%s", erro)
        return 1
    if rodada.get("resultado") == "enviado":
        registro.info(
            "lembrete enviado a %s aparelho(s): %s card(s)",
            rodada.get("aparelhos"),
            rodada.get("cards"),
        )
    elif rodada.get("resultado") == "falhou":
        registro.warning("o aviso não chegou a nenhum aparelho; tento de novo na próxima hora")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
