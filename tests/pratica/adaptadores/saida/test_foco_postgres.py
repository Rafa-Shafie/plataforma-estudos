"""O foco contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_do_foco import RepositorioDoFocoPostgres
from estudos.pratica.aplicacao.portas import RepositorioDoFoco
from tests.pratica.contrato_do_foco import ContratoDoFoco

pytestmark = pytest.mark.integracao


class TestFocoPostgres(ContratoDoFoco):
    @pytest.fixture
    def foco(self, sessao: Session) -> RepositorioDoFoco:
        return RepositorioDoFocoPostgres(sessao)
