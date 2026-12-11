"""Cards suspensos e versões antigas contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from tests.pratica.contrato_das_versoes import ContratoDasVersoesDeCard

pytestmark = pytest.mark.integracao


class TestVersoesPostgres(ContratoDasVersoesDeCard):
    @pytest.fixture
    def cards(self, sessao: Session) -> RepositorioDeCards:
        return RepositorioDeCardsPostgres(sessao)
