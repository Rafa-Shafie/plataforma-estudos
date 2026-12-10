"""Atualiza a cópia de produção do notebook com o que está na `main` (ADR 0041).

Rode na pasta da cópia de produção (nunca na pasta de trabalho), com o Python dela:

    .venv\\Scripts\\python.exe scripts\\atualizar.py --ambiente C:\\Estudos\\config\\ambiente.env

Baixa a `main` (só avança, nunca mistura), instala as dependências do `uv.lock`, recompila a
PWA, faz uma cópia do banco (`copiar.py`) e só então aplica as migrações.
Se a API roda como serviço do Windows, ele é parado antes e ligado de novo no fim, mesmo que
uma etapa falhe; sem o serviço, reiniciar o servidor fica com quem chamou.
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
SERVICO = "estudos-api"
PARAR_O_SERVIDOR = "parar o servidor"
LIGAR_O_SERVIDOR = "ligar o servidor"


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
    com_servico: bool = False,
) -> list[Passo]:
    def ferramenta(nome: str) -> str:
        caminho = achar(nome)
        if caminho is None:
            raise FerramentaAusente(f"Não encontrei '{nome}' no PATH.")
        return caminho

    git, uv, npm = ferramenta("git"), ferramenta("uv"), ferramenta("npm")
    web = raiz / "web"
    baixar = [
        Passo("baixar a main", [git, "fetch", "origin", "main"], raiz),
        Passo("avançar para a main", [git, "merge", "--ff-only", "origin/main"], raiz),
    ]
    instalar = [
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
    if not com_servico:
        return [*baixar, *instalar]

    def servico(nome: str, verbo: str) -> Passo:
        comando = f"{verbo}-Service -Name {SERVICO} -ErrorAction Stop"
        return Passo(nome, [ferramenta("powershell"), "-NoProfile", "-Command", comando], raiz)

    # Parado antes de instalar: o Windows não troca um arquivo que o servidor está usando.
    parar = servico(PARAR_O_SERVIDOR, "Stop")
    ligar = servico(LIGAR_O_SERVIDOR, "Start")
    return [*baixar, parar, *instalar, ligar]


def servico_instalado() -> bool:
    """Se a API roda como serviço do Windows (`instalar_servicos.ps1`)."""
    try:
        consulta = subprocess.run(["sc.exe", "query", SERVICO], capture_output=True, check=False)
    except FileNotFoundError:
        return False
    return consulta.returncode == 0


def ambiente_dos_passos(raiz: Path, variaveis: Mapping[str, str]) -> dict[str, str]:
    """O ambiente atual, mais a configuração do arquivo. Já definido no ambiente vence.

    Se existir a pasta `python` ao lado da cópia, o `uv` instala e procura o Python lá: a cópia
    de produção não depende do Python guardado no perfil do usuário.
    """
    ambiente = {**variaveis, **os.environ, "PYTHONUTF8": "1"}
    # Cópias de verdade, e não ligações para o cache do uv: a conta do serviço só lê C:\Estudos.
    ambiente.setdefault("UV_LINK_MODE", "copy")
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
    com_servico: Callable[[], bool] = servico_instalado,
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
        servico = com_servico()
        etapas = passos(raiz, arquivo_de_ambiente=opcoes.ambiente, achar=achar, com_servico=servico)
    except (ArquivoDeAmbienteInvalido, FerramentaAusente) as erro:
        parser.error(str(erro))

    ambiente = ambiente_dos_passos(raiz, variaveis)
    parado = False
    for indice, passo in enumerate(etapas, start=1):
        print(f"\n=== [{indice}/{len(etapas)}] {passo.nome} ===", flush=True)
        codigo = executar(passo, ambiente)
        if codigo != 0:
            print(f"\nFALHOU em '{passo.nome}'.", flush=True)
            if parado:
                print("Ligando o servidor de novo...", flush=True)
                executar(etapas[-1], ambiente)
            return codigo
        parado = parado or passo.nome == PARAR_O_SERVIDOR
    if servico:
        print("\nAtualizado, com o servidor religado.", flush=True)
    else:
        print("\nAtualizado. Reinicie o servidor para usar a versão nova.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
