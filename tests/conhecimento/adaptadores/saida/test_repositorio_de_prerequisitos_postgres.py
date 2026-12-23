"""Repositório de pré-requisitos contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.repositorio_de_conceitos import (
    RepositorioDeConceitosPostgres,
)
from estudos.conhecimento.adaptadores.saida.repositorio_de_prerequisitos import (
    RepositorioDePrerequisitosPostgres,
)
from estudos.conhecimento.aplicacao.portas import RepositorioDePrerequisitos
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.prerequisito import Prerequisito
from tests.conhecimento.contrato_dos_prerequisitos import (
    A,
    B,
    C,
    ContratoDoRepositorioDePrerequisitos,
)

pytestmark = pytest.mark.integracao


class TestRepositorioDePrerequisitosPostgres(ContratoDoRepositorioDePrerequisitos):
    @pytest.fixture
    def prerequisitos(self, sessao: Session) -> RepositorioDePrerequisitos:
        conceitos = RepositorioDeConceitosPostgres(sessao)
        for conceito_id in (A, B, C):
            conceitos.salvar(Conceito.propor(id=conceito_id, nome=str(conceito_id)))
        return RepositorioDePrerequisitosPostgres(sessao)

    def test_o_banco_recusa_um_conceito_precisar_dele_mesmo(
        self, prerequisitos: RepositorioDePrerequisitos
    ) -> None:
        with pytest.raises(IntegrityError):
            prerequisitos.salvar(Prerequisito(A, A))
