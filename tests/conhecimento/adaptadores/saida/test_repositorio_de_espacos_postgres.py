"""Os espaços contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

from uuid import UUID

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.repositorio_de_espacos import (
    RepositorioDeEspacosPostgres,
)
from estudos.conhecimento.aplicacao.portas import RepositorioDeEspacos
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.espaco import Espaco
from tests.conhecimento.contrato_dos_espacos import ContratoDosEspacos

pytestmark = pytest.mark.integracao


class TestRepositorioDeEspacosPostgres(ContratoDosEspacos):
    @pytest.fixture
    def espacos(self, sessao: Session) -> RepositorioDeEspacos:
        return RepositorioDeEspacosPostgres(sessao)

    def test_o_banco_recusa_um_segundo_padrao(self, espacos: RepositorioDeEspacos) -> None:
        with pytest.raises(IntegrityError):
            espacos.salvar(Espaco(id=EspacoId(UUID(int=9)), nome="Outro", ordem=9, padrao=True))
