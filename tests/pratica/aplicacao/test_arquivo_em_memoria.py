"""O contrato do Arquivo contra o fake."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeCards
from tests.pratica.aplicacao.fakes import RepositorioDeCardsEmMemoria
from tests.pratica.contrato_do_arquivo import ContratoDoArquivo


class TestArquivoEmMemoria(ContratoDoArquivo):
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        return RepositorioDeCardsEmMemoria()
