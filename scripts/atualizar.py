"""Atualiza a cópia de produção do notebook com o que está na `main` (ADR 0041).

Rode na pasta da cópia de produção (nunca na pasta de trabalho), com o Python dela:

    .venv\\Scripts\\python.exe scripts\\atualizar.py --ambiente C:\\Estudos\\config\\ambiente.env

Baixa a `main` (só avança, nunca mistura), instala as dependências do `uv.lock`, recompila a
PWA, faz uma cópia do banco (`copiar.py`) e só então aplica as migrações.
Não reinicia o servidor: quem atualiza decide a hora.
Para na primeira etapa que falhar e devolve o código de saída dela.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    ler_arquivo_de_ambiente,
)

RAIZ = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Passo:
    nome: str
    comando: list[str]
    pasta: Path


Executor = Callable[[Passo, Mapping[str, str]], int]


class FerramentaAusente(RuntimeError):
    """Um programa que a atualização usa não está instalado ou não está no PATH."""


def passos(
    raiz: Path,
    *,
    arquivo_de_ambiente: Path,
    achar: Callable[[str], str | None] = shutil.which,
    python: str = sys.executable,
) -> list[Passo]:
    def ferramenta(nome: str) -> str:
        caminho = achar(nome)
        if caminho is None:
            raise FerramentaAusente(f"Não encontrei '{nome}' no PATH.")
        return caminho

    git, uv, npm = ferramenta("git"), ferramenta("uv"), ferramenta("npm")
    web = raiz / "web"
    return [
        Passo("baixar a main", [git, "fetch", "origin", "main"], raiz),
        Passo("avançar para a main", [git, "merge", "--ff-only", "origin/main"], raiz),
        Passo("dependências do back-end", [uv, "sync", "--frozen", "--no-dev"], raiz),
        Passo("dependências do front", [npm, "ci"], web),
        Passo("compilar a PWA", [npm, "run", "build"], web),
        Passo(
            "cópia antes de migrar",
            [python, "scripts/copiar.py", "fazer", "--ambiente", str(arquivo_de_ambiente)],
            raiz,
        ),
        Passo("migrações do banco", [python, "-m", "alembic", "upgrade", "head"], raiz),
    ]


def ambiente_dos_passos(raiz: Path, variaveis: Mapping[str, str]) -> dict[str, str]:
    """O ambiente atual, mais a configuração do arquivo. Já definido no ambiente vence.

    Se existir a pasta `python` ao lado da cópia, o `uv` instala e procura o Python lá: a cópia
    de produção não depende do Python guardado no perfil do usuário.
    """
    ambiente = {**variaveis, **os.environ, "PYTHONUTF8": "1"}
    pasta_do_python = raiz.parent / "python"
    if pasta_do_python.is_dir():
        ambiente.setdefault("UV_PYTHON_INSTALL_DIR", str(pasta_do_python))
    return ambiente


def _executar(passo: Passo, ambiente: Mapping[str, str]) -> int:
    return subprocess.run(
        passo.comando, cwd=passo.pasta, env=dict(ambiente), check=False
    ).returncode


def main(
    argumentos: Sequence[str],
    *,
    raiz: Path = RAIZ,
    executar: Executor = _executar,
    achar: Callable[[str], str | None] = shutil.which,
) -> int:
    parser = argparse.ArgumentParser(description="Atualiza a cópia de produção.")
    parser.add_argument(
        "--ambiente",
        type=Path,
        required=True,
        help="arquivo com a configuração de produção, uma linha NOME=valor por variável",
    )
    opcoes = parser.parse_args(argumentos)
    if not opcoes.ambiente.is_file():
        parser.error(f"arquivo de configuração não encontrado: {opcoes.ambiente}")
    try:
        variaveis = ler_arquivo_de_ambiente(opcoes.ambiente)
        etapas = passos(raiz, arquivo_de_ambiente=opcoes.ambiente, achar=achar)
    except (ArquivoDeAmbienteInvalido, FerramentaAusente) as erro:
        parser.error(str(erro))

    ambiente = ambiente_dos_passos(raiz, variaveis)
    for indice, passo in enumerate(etapas, start=1):
        print(f"\n=== [{indice}/{len(etapas)}] {passo.nome} ===", flush=True)
        codigo = executar(passo, ambiente)
        if codigo != 0:
            print(f"\nFALHOU em '{passo.nome}'. Nada foi reiniciado.", flush=True)
            return codigo
    print("\nAtualizado. Reinicie o servidor para usar a versão nova.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
