"""A API montada com fakes das portas: testa o contrato HTTP sem banco (ADR 0023)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from estudos.plataforma.api import criar_app
from estudos.plataforma.composicao import CasosDeUso, Portas
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.conhecimento.aplicacao.fakes import (
    RepositorioDaFilaEmMemoria,
    RepositorioDeConceitosEmMemoria,
)
from tests.fakes.comum import GeradorDeIdsSequencial, PublicadorEmMemoria, RelogioFixo
from tests.ingestao.aplicacao.fakes import RepositorioDeDespejosEmMemoria
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO
from tests.pratica.aplicacao.fakes import (
    AgendadorDeTeste,
    RepositorioDaPoliticaEmMemoria,
    RepositorioDeCardsEmMemoria,
    RepositorioDeRevisoesEmMemoria,
)


def cliente_local(app: FastAPI, *, raise_server_exceptions: bool = True) -> TestClient:
    """Um navegador no próprio notebook: é o único pedido que entra sem login (ADR 0028)."""
    return TestClient(
        app,
        base_url="http://127.0.0.1:8000",
        client=("127.0.0.1", 50000),
        raise_server_exceptions=raise_server_exceptions,
    )


class AplicacaoEmMemoria:
    """Faz o papel de `Aplicacao`: a "transação" entrega sempre os mesmos casos de uso."""

    def __init__(self, *, limite_de_novos: int = 10) -> None:
        self.relogio = RelogioFixo(MEIO_DIA)
        self.publicador = PublicadorEmMemoria()
        self.casos = CasosDeUso(
            Portas(
                conceitos=RepositorioDeConceitosEmMemoria(),
                fila=RepositorioDaFilaEmMemoria(),
                cards=RepositorioDeCardsEmMemoria(),
                revisoes=RepositorioDeRevisoesEmMemoria(),
                politica=RepositorioDaPoliticaEmMemoria(),
                despejos=RepositorioDeDespejosEmMemoria(),
                publicador=self.publicador,
                agendador=AgendadorDeTeste(),
                relogio=self.relogio,
                ids=GeradorDeIdsSequencial(),
                parametros=ParametrosDeRevisao(
                    limite_de_novos_por_dia=limite_de_novos,
                    fuso=SAO_PAULO,
                    virada_do_dia=time(3, 0),
                ),
            )
        )

    @contextmanager
    def transacao(self) -> Iterator[CasosDeUso]:
        yield self.casos

    def cliente(self) -> TestClient:
        return cliente_local(criar_app(self.transacao))
