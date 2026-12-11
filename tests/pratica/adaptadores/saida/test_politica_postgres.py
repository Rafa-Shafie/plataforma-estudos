"""A política e o rastro de aprovação contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_da_politica import (
    RepositorioDaPoliticaPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from tests.pratica.contrato_da_politica import ContratoDaPolitica, ContratoDoRastroDeAprovacao

pytestmark = pytest.mark.integracao


class TestPoliticaPostgres(ContratoDaPolitica):
    @pytest.fixture
    def politica(self, sessao: Session) -> RepositorioDaPolitica:
        return RepositorioDaPoliticaPostgres(sessao)


class TestRastroPostgres(ContratoDoRastroDeAprovacao):
    @pytest.fixture
    def cards(self, sessao: Session) -> RepositorioDeCards:
        return RepositorioDeCardsPostgres(sessao)
