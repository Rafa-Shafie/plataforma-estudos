"""Contrato do repositório de conceitos: o fake e o Postgres precisam se comportar igual."""

from __future__ import annotations

from uuid import UUID

from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.conceito import Conceito

ID = ConceitoId(UUID(int=1))


class ContratoDoRepositorioDeConceitos:
    def test_guarda_e_devolve_o_conceito(self, conceitos: RepositorioDeConceitos) -> None:
        conceitos.salvar(Conceito.propor(id=ID, nome="Rotação em AVL", area="Árvores"))

        guardado = conceitos.obter(ID)

        assert guardado is not None
        assert guardado.id == ID
        assert guardado.nome == "Rotação em AVL"
        assert guardado.area == "Árvores"
        assert guardado.situacao is SituacaoDeAprovacao.PROPOSTO

    def test_area_ausente_volta_ausente(self, conceitos: RepositorioDeConceitos) -> None:
        conceitos.salvar(Conceito.propor(id=ID, nome="Heap"))

        guardado = conceitos.obter(ID)

        assert guardado is not None
        assert guardado.area is None

    def test_conceito_inexistente_devolve_none(self, conceitos: RepositorioDeConceitos) -> None:
        assert conceitos.obter(ConceitoId(UUID(int=404))) is None

    def test_salvar_de_novo_atualiza_a_situacao(self, conceitos: RepositorioDeConceitos) -> None:
        conceito = Conceito.propor(id=ID, nome="Heap")
        conceitos.salvar(conceito)

        conceito.aprovar()
        conceitos.salvar(conceito)

        guardado = conceitos.obter(ID)
        assert guardado is not None
        assert guardado.situacao is SituacaoDeAprovacao.APROVADO
