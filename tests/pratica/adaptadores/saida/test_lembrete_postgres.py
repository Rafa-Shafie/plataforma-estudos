"""O lembrete contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_lembrete import RepositorioDeLembretePostgres
from estudos.pratica.aplicacao.portas import RepositorioDeLembrete
from tests.pratica.contrato_do_lembrete import ContratoDoLembrete

pytestmark = pytest.mark.integracao


class TestLembretePostgres(ContratoDoLembrete):
    @pytest.fixture
    def lembretes(self, sessao: Session) -> RepositorioDeLembrete:
        return RepositorioDeLembretePostgres(sessao)
