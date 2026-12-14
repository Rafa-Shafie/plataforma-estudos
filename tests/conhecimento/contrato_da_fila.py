"""Contrato do repositório da fila de aprendizado: o fake e o Postgres se comportam igual."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from estudos.conhecimento.aplicacao.portas import RepositorioDaFila
from estudos.conhecimento.dominio.fila_de_aprendizado import (
    Andamento,
    ItemDaFila,
    ItemId,
    Origem,
    Prioridade,
    TipoDeOrigem,
)

ID = ItemId(UUID(int=1))
ID_404 = ItemId(UUID(int=404))
AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=UTC)


def _item(numero: int = 1, *, registrado_em: datetime = AGORA) -> ItemDaFila:
    return ItemDaFila.registrar(
        id=ItemId(UUID(int=numero)),
        nome="Idempotência",
        area="Sistemas Distribuídos",
        prioridade=Prioridade.MEDIA,
        origem=Origem(TipoDeOrigem.PROJETO, "automações"),
        contexto="O webhook pode chegar duas vezes.",
        agora=registrado_em,
    )


class ContratoDoRepositorioDaFila:
    def test_guarda_e_devolve_o_item_inteiro(self, fila: RepositorioDaFila) -> None:
        fila.salvar(_item())

        guardado = fila.obter(ID)

        assert guardado is not None
        assert (guardado.id, guardado.nome, guardado.area) == (
            ID,
            "Idempotência",
            "Sistemas Distribuídos",
        )
        assert guardado.prioridade is Prioridade.MEDIA
        assert guardado.andamento is Andamento.PENDENTE
        assert guardado.origem == Origem(TipoDeOrigem.PROJETO, "automações")
        assert guardado.contexto == "O webhook pode chegar duas vezes."
        assert guardado.aprofundamento is None
        assert guardado.registrado_em == AGORA
        assert guardado.registrado_em.utcoffset() is not None

    def test_o_que_nao_existe_e_none(self, fila: RepositorioDaFila) -> None:
        assert fila.obter(ID_404) is None
        assert list(fila.listar()) == []

    def test_salvar_de_novo_atualiza(self, fila: RepositorioDaFila) -> None:
        fila.salvar(_item())
        item = fila.obter(ID)
        assert item is not None

        item.priorizar(Prioridade.ALTA)
        item.mudar_andamento(Andamento.ESTUDADO)
        item.aprofundar("Falta o retry.")
        fila.salvar(item)

        [guardado] = fila.listar()
        assert (guardado.prioridade, guardado.andamento, guardado.aprofundamento) == (
            Prioridade.ALTA,
            Andamento.PENDENTE,
            "Falta o retry.",
        )

    def test_guarda_o_descarte_e_a_volta(self, fila: RepositorioDaFila) -> None:
        item = _item()
        item.descartar(AGORA + timedelta(days=1))
        fila.salvar(item)

        descartado = fila.obter(ID)
        assert descartado is not None
        assert descartado.descartado_em == AGORA + timedelta(days=1)

        descartado.restaurar()
        fila.salvar(descartado)

        [restaurado] = fila.listar()
        assert restaurado.descartado_em is None

    def test_mudar_sem_salvar_nao_muda_o_guardado(self, fila: RepositorioDaFila) -> None:
        fila.salvar(_item())
        item = fila.obter(ID)
        assert item is not None

        item.priorizar(Prioridade.BAIXA)

        relido = fila.obter(ID)
        assert relido is not None
        assert relido.prioridade is Prioridade.MEDIA

    def test_lista_do_mais_antigo_ao_mais_novo(self, fila: RepositorioDaFila) -> None:
        fila.salvar(_item(3, registrado_em=AGORA))
        fila.salvar(_item(1, registrado_em=AGORA + timedelta(minutes=1)))
        fila.salvar(_item(2, registrado_em=AGORA))

        assert [item.id.int for item in fila.listar()] == [2, 3, 1]

    def test_travar_a_fila_nao_falha(self, fila: RepositorioDaFila) -> None:
        fila.travar()
        fila.travar()
