"""Como um item da fila aparece nas duas portas de entrada (REST e MCP)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from estudos.conhecimento.aplicacao.fila_de_aprendizado import ItemListado
from estudos.conhecimento.dominio.fila_de_aprendizado import Andamento, Prioridade, TipoDeOrigem


class ItemDaFilaOut(BaseModel):
    item_id: UUID
    nome: str
    area: str
    prioridade: Prioridade
    andamento: Andamento
    origem: TipoDeOrigem
    origem_detalhe: str | None
    contexto: str = Field(description="Por que aprender.")
    aprofundamento: str | None = Field(description="O que mais se quer saber, se pedido depois.")
    registrado_em: datetime
    conceito_id: UUID | None = Field(
        description="O conceito de mesmo nome que já existe no Sabiá, se houver."
    )
    descartado_em: datetime | None = Field(
        description="Preenchido quando o Rafael descartou o assunto."
    )


def item_da_fila_out(item: ItemListado) -> ItemDaFilaOut:
    return ItemDaFilaOut(
        item_id=item.item_id,
        nome=item.nome,
        area=item.area,
        prioridade=item.prioridade,
        andamento=item.andamento,
        origem=item.origem_tipo,
        origem_detalhe=item.origem_detalhe,
        contexto=item.contexto,
        aprofundamento=item.aprofundamento,
        registrado_em=item.registrado_em,
        conceito_id=item.conceito_id,
        descartado_em=item.descartado_em,
    )
