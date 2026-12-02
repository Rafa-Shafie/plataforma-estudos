"""Repositório de conceitos contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.repositorio_de_conceitos import (
    RepositorioDeConceitosPostgres,
)
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from tests.conhecimento.contrato_repositorios import ContratoDoRepositorioDeConceitos

pytestmark = pytest.mark.integracao


class TestRepositorioDeConceitosPostgres(ContratoDoRepositorioDeConceitos):
    @pytest.fixture
    def conceitos(self, sessao: Session) -> RepositorioDeConceitos:
        return RepositorioDeConceitosPostgres(sessao)

    def test_o_banco_recusa_situacao_desconhecida(self, sessao: Session) -> None:
        comando = text(
            "insert into conhecimento.conceito (id, nome, situacao) values (:id, 'Heap', 'xyz')"
        )

        with pytest.raises(IntegrityError, match="ck_conceito_situacao"):
            sessao.execute(comando, {"id": UUID(int=1)})
