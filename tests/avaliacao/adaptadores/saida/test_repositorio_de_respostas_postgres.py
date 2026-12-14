"""O repositório de respostas de Avaliação contra um Postgres de verdade."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.avaliacao.adaptadores.saida.repositorio_de_respostas import (
    RepositorioDeRespostasPostgres,
)
from estudos.avaliacao.aplicacao.portas import RepositorioDeRespostas
from tests.avaliacao.contrato_repositorios import ContratoDoRepositorioDeRespostas

pytestmark = pytest.mark.integracao


class TestRepositorioDeRespostasPostgres(ContratoDoRepositorioDeRespostas):
    @pytest.fixture
    def respostas(self, sessao: Session) -> RepositorioDeRespostas:
        return RepositorioDeRespostasPostgres(sessao)
