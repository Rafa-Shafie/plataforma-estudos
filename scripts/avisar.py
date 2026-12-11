"""Uma rodada do sinal de vida do notebook (ADR 0041, item 6).

    python scripts/avisar.py --ambiente C:\\Estudos\\config\\ambiente.env [--log ARQUIVO]

Confere o servidor e o túnel. Se estiver tudo certo, manda o sinal ao healthchecks.io; se não,
manda o sinal de falha, que avisa na hora. Sem o endereço configurado, não faz nada. O registro
guarda só o que deu errado, nunca o endereço.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    ler_arquivo_de_ambiente,
)
from estudos.plataforma.aviso import (
    VARIAVEL_DO_AVISO_DO_SERVIDOR,
    AvisoInvalido,
    conferir_o_servidor,
    endereco_do_aviso,
    enviar_sinal,
)

registro = logging.getLogger("aviso")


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
    parser = argparse.ArgumentParser(description="Sinal de vida do notebook.")
    parser.add_argument("--ambiente", type=Path, required=True, help="arquivo de configuração")
    parser.add_argument("--log", type=Path, help="grava o que deu errado neste arquivo")
    opcoes = parser.parse_args(argumentos)
    if not opcoes.ambiente.is_file():
        parser.error(f"arquivo de configuração não encontrado: {opcoes.ambiente}")
    _configurar_registro(opcoes.log)

    try:
        endereco = endereco_do_aviso(
            ler_arquivo_de_ambiente(opcoes.ambiente), VARIAVEL_DO_AVISO_DO_SERVIDOR
        )
    except (ArquivoDeAmbienteInvalido, AvisoInvalido) as erro:
        registro.error("%s", erro)
        return 1
    if endereco is None:
        return 0

    problemas = conferir_o_servidor()
    chegou = enviar_sinal(endereco, falhou=bool(problemas))
    if problemas:
        registro.error("avisei a falha: %s", "; ".join(problemas))
        return 1
    if not chegou:
        registro.warning("o healthchecks.io não recebeu o sinal")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
