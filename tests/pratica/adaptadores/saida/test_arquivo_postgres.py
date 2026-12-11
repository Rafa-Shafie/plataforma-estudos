"""O contrato do Arquivo contra o Postgres."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from tests.pratica.contrato_do_arquivo import ContratoDoArquivo

pytestmark = pytest.mark.integracao


class TestArquivoPostgres(ContratoDoArquivo):
    @pytest.fixture
    def cards(self, sessao: Session) -> RepositorioDeCards:
        return RepositorioDeCardsPostgres(sessao)
