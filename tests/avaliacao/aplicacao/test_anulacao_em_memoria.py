"""O fake de respostas cumpre o contrato da anulação."""

from __future__ import annotations

import pytest

from estudos.avaliacao.aplicacao.portas import RepositorioDeRespostas
from tests.avaliacao.aplicacao.fakes import RepositorioDeRespostasEmMemoria
from tests.avaliacao.contrato_da_anulacao import ContratoDaAnulacaoDeRespostas


class TestAnulacaoEmMemoria(ContratoDaAnulacaoDeRespostas):
    @pytest.fixture
    def respostas(self) -> RepositorioDeRespostas:
        return RepositorioDeRespostasEmMemoria()
