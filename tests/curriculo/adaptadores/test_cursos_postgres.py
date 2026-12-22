"""Cursos contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.curriculo.adaptadores.saida.repositorio_de_cursos import RepositorioDeCursosPostgres
from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from tests.curriculo.contrato_repositorios import ContratoDosCursos

pytestmark = pytest.mark.integracao


class TestCursosPostgres(ContratoDosCursos):
    @pytest.fixture
    def cursos(self, sessao: Session) -> RepositorioDeCursos:
        return RepositorioDeCursosPostgres(sessao)
