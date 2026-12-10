"""O arquivo de configuração do notebook: uma linha `NOME=valor` por variável (ADR 0041).

A cópia de produção guarda a configuração e as senhas fora do repositório, num arquivo só.
O servidor, a atualização e (nas próximas etapas) a cópia diária e o sinal de vida leem o
mesmo arquivo. Mensagens de erro nunca repetem o valor de uma linha: pode ser uma senha.
"""

from __future__ import annotations

import os
import re
from collections.abc import MutableMapping
from pathlib import Path

_NOME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class ArquivoDeAmbienteInvalido(ValueError):
    """Uma linha do arquivo de configuração não está no formato `NOME=valor`."""


def ler_arquivo_de_ambiente(caminho: Path) -> dict[str, str]:
    """Lê `NOME=valor`; linhas em branco e as que começam com `#` são ignoradas.

    Aspas simples ou duplas em volta do valor são tiradas. O Bloco de Notas pode gravar um
    marcador no começo do arquivo (BOM): ele é aceito.
    """
    variaveis: dict[str, str] = {}
    texto = caminho.read_text(encoding="utf-8-sig")
    for numero, linha in enumerate(texto.splitlines(), start=1):
        limpa = linha.strip()
        if not limpa or limpa.startswith("#"):
            continue
        nome, separador, valor = limpa.partition("=")
        nome = nome.strip()
        if not separador or not _NOME.fullmatch(nome):
            raise ArquivoDeAmbienteInvalido(f"{caminho.name}, linha {numero}: use NOME=valor.")
        variaveis[nome] = _sem_aspas(valor.strip())
    return variaveis


def aplicar_arquivo_de_ambiente(
    caminho: Path, destino: MutableMapping[str, str] | None = None
) -> None:
    """Põe as variáveis do arquivo no ambiente. O que já estava definido vence o arquivo."""
    ambiente = os.environ if destino is None else destino
    for nome, valor in ler_arquivo_de_ambiente(caminho).items():
        ambiente.setdefault(nome, valor)


def _sem_aspas(valor: str) -> str:
    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
        return valor[1:-1]
    return valor
