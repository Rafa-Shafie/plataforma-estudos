"""Os fakes cumprem o contrato da política e do rastro de aprovação."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from tests.pratica.aplicacao.fakes import (
    RepositorioDaPoliticaEmMemoria,
    RepositorioDeCardsEmMemoria,
)
from tests.pratica.contrato_da_politica import ContratoDaPolitica, ContratoDoRastroDeAprovacao


class TestPoliticaEmMemoria(ContratoDaPolitica):
    @pytest.fixture
    def politica(self) -> RepositorioDaPolitica:
        return RepositorioDaPoliticaEmMemoria()


class TestRastroEmMemoria(ContratoDoRastroDeAprovacao):
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        return RepositorioDeCardsEmMemoria()
