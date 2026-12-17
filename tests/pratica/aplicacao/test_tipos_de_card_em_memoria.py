"""O fake guarda cada tipo de card como o Postgres guarda."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeCards
from tests.pratica.aplicacao.fakes import RepositorioDeCardsEmMemoria
from tests.pratica.contrato_dos_tipos_de_card import ContratoDosTiposDeCard


class TestTiposDeCardEmMemoria(ContratoDosTiposDeCard):
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        return RepositorioDeCardsEmMemoria()
