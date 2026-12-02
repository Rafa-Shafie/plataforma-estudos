"""O fake do repositório de conceitos cumpre o mesmo contrato que o Postgres."""

from __future__ import annotations

import pytest

from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from tests.conhecimento.aplicacao.fakes import RepositorioDeConceitosEmMemoria
from tests.conhecimento.contrato_repositorios import ContratoDoRepositorioDeConceitos


class TestRepositorioDeConceitosEmMemoria(ContratoDoRepositorioDeConceitos):
    @pytest.fixture
    def conceitos(self) -> RepositorioDeConceitos:
        return RepositorioDeConceitosEmMemoria()
