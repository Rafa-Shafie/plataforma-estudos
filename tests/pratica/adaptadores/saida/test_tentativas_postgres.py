"""O caderno de erros contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_tentativas import (
    RepositorioDeTentativasPostgres,
)
from estudos.pratica.aplicacao.portas import RepositorioDeTentativas
from tests.pratica.contrato_das_tentativas import ContratoDasTentativas

pytestmark = pytest.mark.integracao


class TestTentativasPostgres(ContratoDasTentativas):
    @pytest.fixture
    def tentativas(self, sessao: Session) -> RepositorioDeTentativas:
        return RepositorioDeTentativasPostgres(sessao)
