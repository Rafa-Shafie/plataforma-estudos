"""Os fakes de repositório precisam cumprir o mesmo contrato que o Postgres cumpre."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeCards, RepositorioDeRevisoes
from tests.pratica.aplicacao.fakes import (
    RepositorioDeCardsEmMemoria,
    RepositorioDeRevisoesEmMemoria,
)
from tests.pratica.contrato_repositorios import (
    ContratoDoRepositorioDeCards,
    ContratoDoRepositorioDeRevisoes,
)


class TestRepositorioDeCardsEmMemoria(ContratoDoRepositorioDeCards):
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        return RepositorioDeCardsEmMemoria()


class TestRepositorioDeRevisoesEmMemoria(ContratoDoRepositorioDeRevisoes):
    @pytest.fixture
    def revisoes(self) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesEmMemoria()
