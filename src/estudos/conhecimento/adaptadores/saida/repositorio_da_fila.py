"""A fila de aprendizado no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.modelos import ItemDaFilaRegistro
from estudos.conhecimento.dominio.fila_de_aprendizado import (
    Andamento,
    ItemDaFila,
    ItemId,
    Origem,
    Prioridade,
    TipoDeOrigem,
)

# Número do cadeado do Postgres que protege o registro na fila (os outros são 001 e 002).
_CADEADO_DA_FILA = 7_242_003


class RepositorioDaFilaPostgres:
    """Cumpre a porta `RepositorioDaFila`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def travar(self) -> None:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DA_FILA)))

    def obter(self, item_id: ItemId) -> ItemDaFila | None:
        registro = self._sessao.get(ItemDaFilaRegistro, item_id)
        return None if registro is None else _para_dominio(registro)

    def salvar(self, item: ItemDaFila) -> None:
        self._sessao.merge(
            ItemDaFilaRegistro(
                id=item.id,
                nome=item.nome,
                area=item.area,
                prioridade=item.prioridade.value,
                andamento=item.andamento.value,
                origem=item.origem.tipo.value,
                origem_detalhe=item.origem.detalhe,
                contexto=item.contexto,
                aprofundamento=item.aprofundamento,
                registrado_em=item.registrado_em,
                descartado_em=item.descartado_em,
            )
        )
        self._sessao.flush()

    def listar(self) -> Sequence[ItemDaFila]:
        consulta = select(ItemDaFilaRegistro).order_by(
            ItemDaFilaRegistro.registrado_em, ItemDaFilaRegistro.id
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]


def _para_dominio(registro: ItemDaFilaRegistro) -> ItemDaFila:
    return ItemDaFila(
        id=ItemId(registro.id),
        nome=registro.nome,
        area=registro.area,
        prioridade=Prioridade(registro.prioridade),
        origem=Origem(TipoDeOrigem(registro.origem), registro.origem_detalhe),
        contexto=registro.contexto,
        registrado_em=registro.registrado_em,
        andamento=Andamento(registro.andamento),
        aprofundamento=registro.aprofundamento,
        descartado_em=registro.descartado_em,
    )
