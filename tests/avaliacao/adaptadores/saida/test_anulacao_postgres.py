"""A anulação de respostas contra um Postgres de verdade."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.avaliacao.adaptadores.saida.repositorio_de_respostas import (
    RepositorioDeRespostasPostgres,
)
from estudos.avaliacao.aplicacao.portas import RepositorioDeRespostas
from tests.avaliacao.contrato_da_anulacao import ContratoDaAnulacaoDeRespostas

pytestmark = pytest.mark.integracao


class TestAnulacaoPostgres(ContratoDaAnulacaoDeRespostas):
    @pytest.fixture
    def respostas(self, sessao: Session) -> RepositorioDeRespostas:
        return RepositorioDeRespostasPostgres(sessao)
