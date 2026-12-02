"""Pipeline de qualidade: fonte única, igual na máquina local e no GitHub Actions.

Rode com `uv run python scripts/ci.py`. Para na primeira etapa que falhar
e devolve o código de saída dela (ADR 0004).

Os testes que usam o Postgres (marcados `integracao`) precisam do Docker e ficam de fora do
padrão. Para incluí-los, como o GitHub faz: `uv run python scripts/ci.py --integracao`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from collections.abc import Sequence

PY = sys.executable

LINT_IMPORTS = "from importlinter.cli import lint_imports_command; lint_imports_command()"


def etapas(*, com_integracao: bool) -> list[tuple[str, list[str]]]:
    lista = [
        ("ruff check", [PY, "-m", "ruff", "check", "."]),
        ("ruff format --check", [PY, "-m", "ruff", "format", "--check", "."]),
        ("mypy --strict", [PY, "-m", "mypy"]),
        ("import-linter", [PY, "-c", LINT_IMPORTS, ".importlinter"]),
        ("pytest", [PY, "-m", "pytest"]),
    ]
    if com_integracao:
        lista.append(("pytest (integracao, Postgres)", [PY, "-m", "pytest", "-m", "integracao"]))
    return lista


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Pipeline de qualidade do projeto.")
    parser.add_argument(
        "--integracao",
        action="store_true",
        help="inclui os testes que usam um Postgres real (precisa do Docker rodando)",
    )
    opcoes = parser.parse_args(argumentos)

    pipeline = etapas(com_integracao=opcoes.integracao)
    ambiente = {**os.environ, "PYTHONUTF8": "1"}
    for indice, (nome, comando) in enumerate(pipeline, start=1):
        print(f"\n=== [{indice}/{len(pipeline)}] {nome} ===", flush=True)
        inicio = time.monotonic()
        resultado = subprocess.run(comando, env=ambiente, check=False)
        duracao = time.monotonic() - inicio
        if resultado.returncode != 0:
            print(f"\nFALHOU em '{nome}' ({duracao:.1f}s). CI reprovado.", flush=True)
            return resultado.returncode
        print(f"OK '{nome}' ({duracao:.1f}s)", flush=True)
    print("\nCI aprovado: todas as etapas passaram.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
