"""Pipeline de qualidade: fonte única, igual na máquina local e no GitHub Actions.

Rode com `uv run python scripts/ci.py`. Para na primeira etapa que falhar
e devolve o código de saída dela (ADR 0004).
"""

from __future__ import annotations

import os
import subprocess
import sys
import time

PY = sys.executable

LINT_IMPORTS = "from importlinter.cli import lint_imports_command; lint_imports_command()"

ETAPAS: list[tuple[str, list[str]]] = [
    ("ruff check", [PY, "-m", "ruff", "check", "."]),
    ("ruff format --check", [PY, "-m", "ruff", "format", "--check", "."]),
    ("mypy --strict", [PY, "-m", "mypy"]),
    ("import-linter", [PY, "-c", LINT_IMPORTS, ".importlinter"]),
    ("pytest", [PY, "-m", "pytest"]),
]


def main() -> int:
    ambiente = {**os.environ, "PYTHONUTF8": "1"}
    for indice, (nome, comando) in enumerate(ETAPAS, start=1):
        print(f"\n=== [{indice}/{len(ETAPAS)}] {nome} ===", flush=True)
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
    sys.exit(main())
