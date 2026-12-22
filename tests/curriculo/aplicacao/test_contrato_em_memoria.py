"""O fake de cursos cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from tests.curriculo.aplicacao.fakes import RepositorioDeCursosEmMemoria
from tests.curriculo.contrato_repositorios import ContratoDosCursos


class TestCursosEmMemoria(ContratoDosCursos):
    @pytest.fixture
    def cursos(self) -> RepositorioDeCursos:
        return RepositorioDeCursosEmMemoria()
