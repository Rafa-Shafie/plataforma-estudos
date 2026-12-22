"""O fake do foco cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDoFoco
from tests.pratica.aplicacao.fakes import RepositorioDoFocoEmMemoria
from tests.pratica.contrato_do_foco import ContratoDoFoco


class TestFocoEmMemoria(ContratoDoFoco):
    @pytest.fixture
    def foco(self) -> RepositorioDoFoco:
        return RepositorioDoFocoEmMemoria()
