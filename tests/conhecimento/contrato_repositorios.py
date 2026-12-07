"""Contrato do repositório de conceitos: o fake e o Postgres precisam se comportar igual."""

from __future__ import annotations

from uuid import UUID

from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.conceito import Conceito

ID = ConceitoId(UUID(int=1))
ID_404 = ConceitoId(UUID(int=404))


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

    def test_obter_varios_traz_so_os_que_existem(self, conceitos: RepositorioDeConceitos) -> None:
        for numero, nome in ((1, "Heap"), (2, "Pilha"), (3, "Fila")):
            conceitos.salvar(Conceito.propor(id=ConceitoId(UUID(int=numero)), nome=nome))

        varios = conceitos.obter_varios({ConceitoId(UUID(int=1)), ConceitoId(UUID(int=3)), ID_404})

        assert sorted((c.id.int, c.nome) for c in varios) == [(1, "Heap"), (3, "Fila")]

    def test_obter_varios_sem_ids_devolve_vazio(self, conceitos: RepositorioDeConceitos) -> None:
        conceitos.salvar(Conceito.propor(id=ID, nome="Heap"))

        assert list(conceitos.obter_varios(set())) == []

    def test_guarda_o_nivel_ou_a_falta_dele(self, conceitos: RepositorioDeConceitos) -> None:
        sem_nivel = ConceitoId(UUID(int=2))
        conceitos.salvar(Conceito.propor(id=ID, nome="Heap", nivel=NivelDoConceito.AVANCADO))
        conceitos.salvar(Conceito.propor(id=sem_nivel, nome="Pilha"))

        com, sem = conceitos.obter(ID), conceitos.obter(sem_nivel)

        assert com is not None
        assert com.nivel is NivelDoConceito.AVANCADO
        assert sem is not None
        assert sem.nivel is None

    def test_salvar_de_novo_guarda_a_edicao(self, conceitos: RepositorioDeConceitos) -> None:
        conceito = Conceito.propor(id=ID, nome="Heap", area="Árvores")
        conceitos.salvar(conceito)

        conceito.editar(nome="Min-heap", area=None)
        conceitos.salvar(conceito)

        guardado = conceitos.obter(ID)
        assert guardado is not None
        assert (guardado.nome, guardado.area) == ("Min-heap", None)
