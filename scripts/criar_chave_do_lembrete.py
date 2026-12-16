"""Cria a chave que identifica o servidor nos avisos do lembrete (ADR 0055). Uma vez só.

    python scripts/criar_chave_do_lembrete.py --ambiente C:\\Estudos\\config\\ambiente.env

Acrescenta a linha no fim do arquivo de configuração, sem mostrar a chave. Se ela já existe,
não mexe: trocar a chave desliga o lembrete de todos os aparelhos.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    ler_arquivo_de_ambiente,
)
from estudos.plataforma.configuracao import VARIAVEL_DA_CHAVE_DO_LEMBRETE
from estudos.pratica.adaptadores.saida.web_push import gerar_chave_privada


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Cria a chave do lembrete de revisão.")
    parser.add_argument("--ambiente", type=Path, required=True, help="arquivo de configuração")
    opcoes = parser.parse_args(argumentos)
    if not opcoes.ambiente.is_file():
        parser.error(f"arquivo de configuração não encontrado: {opcoes.ambiente}")
    try:
        variaveis = ler_arquivo_de_ambiente(opcoes.ambiente)
    except ArquivoDeAmbienteInvalido as erro:
        parser.error(str(erro))
    if variaveis.get(VARIAVEL_DA_CHAVE_DO_LEMBRETE, "").strip():
        print("A chave do lembrete já existe; nada foi mudado.")
        return 0
    antes = opcoes.ambiente.read_bytes()
    quebra = b"" if not antes or antes.endswith(b"\n") else b"\n"
    linha = f"{VARIAVEL_DA_CHAVE_DO_LEMBRETE}={gerar_chave_privada()}\n".encode("ascii")
    with opcoes.ambiente.open("ab") as arquivo:
        arquivo.write(quebra + linha)
    print("Chave do lembrete criada no arquivo de configuração.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
