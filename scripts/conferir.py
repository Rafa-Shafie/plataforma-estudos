"""Uma rodada da conferência dos cards por um segundo modelo (ADR 0046).

    python scripts/conferir.py [--log C:\\Estudos\\logs\\conferencia.log]
    python scripts/conferir.py --ambiente C:\\Estudos\\config\\ambiente.env

Com a porta das rotinas no arquivo de configuração, fala com o Sabiá na nuvem (ADR 0065). Sem
ela, com o servidor do próprio notebook.

Sem card esperando, não chama o modelo e não escreve nada. No registro vão só contagens.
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
from estudos.plataforma.conferidor import (
    API_LOCAL,
    MODELO,
    ApiPorHttp,
    ConferenciaFalhou,
    api_das_rotinas,
    chamar_claude,
    conferir,
)

registro = logging.getLogger("conferencia")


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
    parser = argparse.ArgumentParser(description="Confere os cards que esperam um segundo modelo.")
    parser.add_argument("--api", default=API_LOCAL, help="endereço local do servidor")
    parser.add_argument("--ambiente", type=Path, help="arquivo de configuração")
    parser.add_argument("--log", type=Path, help="grava o que aconteceu neste arquivo")
    opcoes = parser.parse_args(argumentos)
    _configurar_registro(opcoes.log)

    try:
        configuracao = {} if opcoes.ambiente is None else ler_arquivo_de_ambiente(opcoes.ambiente)
        api = api_das_rotinas(configuracao) or ApiPorHttp(opcoes.api)
        balanco = conferir(api, chamar_claude)
    except (ArquivoDeAmbienteInvalido, ConferenciaFalhou) as erro:
        registro.error("%s", erro)
        return 1
    except Exception:
        # Sem tela quando roda agendado: o que der errado precisa ficar no registro.
        registro.exception("a conferência falhou")
        return 1
    if balanco.enviados:
        registro.info(
            "%s conferiu %d: %d aprovados, %d corrigidos, %d retidos, %d ignorados, "
            "%d recusados, %d sem parecer",
            MODELO,
            balanco.enviados,
            balanco.aprovado,
            balanco.corrigido,
            balanco.retido,
            balanco.ignorado,
            balanco.recusado,
            balanco.sem_parecer,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
