"""O contrato da conferência contra o fake."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from tests.pratica.aplicacao.fakes import (
    RepositorioDaPoliticaEmMemoria,
    RepositorioDeCardsEmMemoria,
)
from tests.pratica.contrato_da_conferencia import ContratoDaConferencia


class TestConferenciaEmMemoria(ContratoDaConferencia):
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        return RepositorioDeCardsEmMemoria()

    @pytest.fixture
    def politica(self) -> RepositorioDaPolitica:
        return RepositorioDaPoliticaEmMemoria()
