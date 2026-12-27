"""As metas contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_metas import RepositorioDeMetasPostgres
from estudos.pratica.aplicacao.portas import RepositorioDeMetas
from tests.pratica.contrato_das_metas import ContratoDasMetas

pytestmark = pytest.mark.integracao


class TestMetasPostgres(ContratoDasMetas):
    @pytest.fixture
    def metas(self, sessao: Session) -> RepositorioDeMetas:
        return RepositorioDeMetasPostgres(sessao)
