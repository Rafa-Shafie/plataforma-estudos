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

    def test_listar_traz_so_a_situacao_pedida_por_nome_sem_diferenciar_maiusculas(
        self, conceitos: RepositorioDeConceitos
    ) -> None:
        # O 1 e o 4 têm o mesmo nome ("heap" e "Heap"): o desempate é pelo id.
        for numero, nome in ((4, "heap"), (3, "B-tree"), (1, "Heap"), (2, "avl")):
            conceitos.salvar(Conceito.propor(id=ConceitoId(UUID(int=numero)), nome=nome))
        aprovado = Conceito.propor(id=ConceitoId(UUID(int=5)), nome="Fila")
        aprovado.aprovar()
        conceitos.salvar(aprovado)
        descartado = Conceito.propor(id=ConceitoId(UUID(int=6)), nome="Pilha")
        descartado.descartar()
        conceitos.salvar(descartado)

        propostos = conceitos.listar(situacao=SituacaoDeAprovacao.PROPOSTO)

        assert [conceito.id.int for conceito in propostos] == [2, 3, 1, 4]
        assert [c.id.int for c in conceitos.listar(situacao=SituacaoDeAprovacao.APROVADO)] == [5]
        assert [c.id.int for c in conceitos.listar(situacao=SituacaoDeAprovacao.DESCARTADO)] == [6]

    def test_listar_sem_nenhum_devolve_vazio(self, conceitos: RepositorioDeConceitos) -> None:
        assert conceitos.listar(situacao=SituacaoDeAprovacao.PROPOSTO) == []
