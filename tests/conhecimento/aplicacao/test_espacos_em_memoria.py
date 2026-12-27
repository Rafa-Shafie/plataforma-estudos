"""O fake dos espaços cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.conhecimento.aplicacao.portas import RepositorioDeEspacos
from tests.conhecimento.aplicacao.fakes import RepositorioDeEspacosEmMemoria
from tests.conhecimento.contrato_dos_espacos import ContratoDosEspacos


class TestEspacosEmMemoria(ContratoDosEspacos):
    @pytest.fixture
    def espacos(self) -> RepositorioDeEspacos:
        return RepositorioDeEspacosEmMemoria()
