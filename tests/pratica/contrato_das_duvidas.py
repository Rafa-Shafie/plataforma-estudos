"""Contrato do repositório do diário de dúvidas (ADR 0053): o fake e o Postgres iguais."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeDuvidas
from estudos.pratica.dominio.duvida import DeOnde, Duvida, DuvidaId, OrigemDaDuvida
from tests.pratica.contrato_repositorios import BASE


def duvida(numero: int, *, minutos: int = 0, pergunta: str = "Por que um heap?") -> Duvida:
    return Duvida.registrar(
        id=DuvidaId(UUID(int=numero)),
        pergunta=pergunta,
        origem=DeOnde(OrigemDaDuvida.CURSO, "Java com IA"),
        conceito_id=ConceitoId(UUID(int=99)),
        agora=BASE + timedelta(minutes=minutos),
    )


def campos(d: Duvida) -> tuple[object, ...]:
    return (
        d.id,
        d.pergunta,
        d.origem,
        d.conceito_id,
        d.registrada_em,
        d.resolvida_em,
        d.entendimento,
        d.descartada_em,
    )


class ContratoDasDuvidas:
    def test_guarda_e_devolve_todos_os_campos(self, duvidas: RepositorioDeDuvidas) -> None:
        nova = duvida(1)
        nova.resolver(BASE + timedelta(days=1), "A raiz é sempre o menor.")
        nova.descartar(BASE + timedelta(days=2))

        duvidas.salvar(nova)
        achada = duvidas.obter(nova.id)

        assert achada is not None
        assert campos(achada) == campos(nova)

    def test_salvar_de_novo_atualiza_em_vez_de_duplicar(
        self, duvidas: RepositorioDeDuvidas
    ) -> None:
        nova = duvida(1)
        duvidas.salvar(nova)
        nova.resolver(BASE + timedelta(days=1))
        duvidas.salvar(nova)

        [achada] = duvidas.listar()
        assert achada.resolvida

        achada.reabrir()
        duvidas.salvar(achada)

        [reaberta] = duvidas.listar()
        assert not reaberta.resolvida

    def test_lista_da_mais_antiga_a_mais_nova(self, duvidas: RepositorioDeDuvidas) -> None:
        duvidas.travar()
        duvidas.salvar(duvida(2, minutos=5))
        duvidas.salvar(duvida(1, minutos=10))
        duvidas.salvar(duvida(3, minutos=0))

        assert [d.id.int for d in duvidas.listar()] == [3, 2, 1]

    def test_o_que_nao_existe_volta_vazio(self, duvidas: RepositorioDeDuvidas) -> None:
        assert duvidas.obter(DuvidaId(UUID(int=7))) is None
        assert duvidas.listar() == []
