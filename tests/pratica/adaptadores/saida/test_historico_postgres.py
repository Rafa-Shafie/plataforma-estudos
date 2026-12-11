"""O histórico de revisões contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_revisoes import (
    RepositorioDeRevisoesPostgres,
)
from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from tests.pratica.contrato_do_historico import ContratoDoHistoricoDeRevisoes

pytestmark = pytest.mark.integracao


class TestHistoricoPostgres(ContratoDoHistoricoDeRevisoes):
    @pytest.fixture
    def revisoes(self, sessao: Session) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesPostgres(sessao)
