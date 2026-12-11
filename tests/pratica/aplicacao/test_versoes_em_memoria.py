"""O fake de cards cumpre o contrato das versões."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeCards
from tests.pratica.aplicacao.fakes import RepositorioDeCardsEmMemoria
from tests.pratica.contrato_das_versoes import ContratoDasVersoesDeCard


class TestVersoesEmMemoria(ContratoDasVersoesDeCard):
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        return RepositorioDeCardsEmMemoria()
