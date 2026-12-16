"""O diário de dúvidas contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_duvidas import RepositorioDeDuvidasPostgres
from estudos.pratica.aplicacao.portas import RepositorioDeDuvidas
from tests.pratica.contrato_das_duvidas import ContratoDasDuvidas

pytestmark = pytest.mark.integracao


class TestDuvidasPostgres(ContratoDasDuvidas):
    @pytest.fixture
    def duvidas(self, sessao: Session) -> RepositorioDeDuvidas:
        return RepositorioDeDuvidasPostgres(sessao)
