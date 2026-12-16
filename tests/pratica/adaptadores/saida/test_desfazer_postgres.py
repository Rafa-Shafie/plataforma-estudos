"""O desfazer no repositório de revisões, contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_revisoes import (
    RepositorioDeRevisoesPostgres,
)
from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from tests.pratica.contrato_do_desfazer import ContratoDoDesfazerRevisoes

pytestmark = pytest.mark.integracao


class TestDesfazerPostgres(ContratoDoDesfazerRevisoes):
    @pytest.fixture
    def revisoes(self, sessao: Session) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesPostgres(sessao)
