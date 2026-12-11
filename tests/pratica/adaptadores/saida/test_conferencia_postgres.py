"""O contrato da conferência contra o Postgres."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_da_politica import (
    RepositorioDaPoliticaPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from tests.pratica.contrato_da_conferencia import ContratoDaConferencia

pytestmark = pytest.mark.integracao


class TestConferenciaPostgres(ContratoDaConferencia):
    @pytest.fixture
    def cards(self, sessao: Session) -> RepositorioDeCards:
        return RepositorioDeCardsPostgres(sessao)

    @pytest.fixture
    def politica(self, sessao: Session) -> RepositorioDaPolitica:
        return RepositorioDaPoliticaPostgres(sessao)
