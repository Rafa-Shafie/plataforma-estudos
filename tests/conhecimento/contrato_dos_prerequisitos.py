"""Contrato do repositório de pré-requisitos: o fake e o Postgres se comportam igual."""

from __future__ import annotations

from uuid import UUID

from estudos.conhecimento.aplicacao.portas import RepositorioDePrerequisitos
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.prerequisito import Prerequisito

A, B, C = (ConceitoId(UUID(int=numero)) for numero in (1, 2, 3))


class ContratoDoRepositorioDePrerequisitos:
    def test_guarda_e_devolve_a_ligacao_na_direcao_certa(
        self, prerequisitos: RepositorioDePrerequisitos
    ) -> None:
        prerequisitos.salvar(Prerequisito(A, B))

        assert prerequisitos.obter(A, B) == Prerequisito(A, B)
        assert prerequisitos.obter(B, A) is None

    def test_salvar_o_mesmo_par_substitui(self, prerequisitos: RepositorioDePrerequisitos) -> None:
        prerequisitos.salvar(Prerequisito(A, B))

        prerequisitos.salvar(Prerequisito(A, B, removido=True))

        assert prerequisitos.listar() == [Prerequisito(A, B, removido=True)]

    def test_lista_tudo_pela_ordem_dos_identificadores(
        self, prerequisitos: RepositorioDePrerequisitos
    ) -> None:
        for ligacao in (Prerequisito(B, C), Prerequisito(A, C), Prerequisito(A, B)):
            prerequisitos.salvar(ligacao)

        assert prerequisitos.listar() == [
            Prerequisito(A, B),
            Prerequisito(A, C),
            Prerequisito(B, C),
        ]
