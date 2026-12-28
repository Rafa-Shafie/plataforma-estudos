"""Liga a demonstração dentro do contêiner (ADR 0067): banco, exemplos, servidor e repasse.

Só roda com o banco descartável de `demonstracao.yml`. Fora dele, para antes de tocar em nada.
"""

from __future__ import annotations

import asyncio
import os
import sys
import threading

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

from demonstracao.exemplos import RelogioAjustavel, semear
from demonstracao.repassador import repassar
from estudos.plataforma.composicao import Aplicacao
from estudos.plataforma.configuracao import Configuracao
from estudos.plataforma.persistencia.sessao import criar_engine, criar_fabrica_de_sessoes
from estudos.plataforma.relogio_e_ids import GeradorDeIdsAleatorios, RelogioDoSistema
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs

# O nome do serviço em `demonstracao.yml`: só existe na rede da demonstração.
BANCO_DA_DEMONSTRACAO = "banco-demo"
PORTA_DO_SERVIDOR = 8000
PORTA_DO_REPASSE = 8080


def e_o_banco_da_demonstracao(endereco: str) -> bool:
    return make_url(endereco).host == BANCO_DA_DEMONSTRACAO


def preparar(configuracao: Configuracao) -> bool:
    """Põe as tabelas no banco e cria os exemplos, se ele estiver vazio."""
    command.upgrade(Config("alembic.ini"), "head")
    relogio = RelogioAjustavel(RelogioDoSistema().agora())
    aplicacao = Aplicacao(
        fabrica=criar_fabrica_de_sessoes(criar_engine(configuracao.banco_url)),
        relogio=relogio,
        ids=GeradorDeIdsAleatorios(),
        agendador=AgendadorFsrs(retencao_desejada=configuracao.retencao_desejada),
        parametros=configuracao.parametros_de_revisao(),
    )
    return semear(aplicacao.transacao, relogio)


def main() -> int:
    configuracao = Configuracao.do_ambiente()
    if not e_o_banco_da_demonstracao(configuracao.banco_url):
        print(
            "A demonstração só roda pelo Compose: docker compose -f demonstracao.yml up --build",
            file=sys.stderr,
        )
        return 1
    preparar(configuracao)

    threading.Thread(
        target=asyncio.run,
        args=(
            repassar(
                ouvir_em="0.0.0.0", porta=PORTA_DO_REPASSE, porta_do_servidor=PORTA_DO_SERVIDOR
            ),
        ),
        daemon=True,
    ).start()
    porta = os.environ.get("DEMO_PORTA", str(PORTA_DO_SERVIDOR))
    print(f"\n  Demonstração no ar: abra http://127.0.0.1:{porta}\n", flush=True)
    uvicorn.run(
        "estudos.plataforma.api:criar_app_do_ambiente",
        factory=True,
        host="127.0.0.1",
        port=PORTA_DO_SERVIDOR,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
