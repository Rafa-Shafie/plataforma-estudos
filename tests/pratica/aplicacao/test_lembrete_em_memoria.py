"""O fake do lembrete cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeLembrete
from tests.pratica.aplicacao.fakes import RepositorioDeLembreteEmMemoria
from tests.pratica.contrato_do_lembrete import ContratoDoLembrete


class TestLembreteEmMemoria(ContratoDoLembrete):
    @pytest.fixture
    def lembretes(self) -> RepositorioDeLembrete:
        return RepositorioDeLembreteEmMemoria()
