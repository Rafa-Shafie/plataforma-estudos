"""Como uma dúvida aparece nas duas portas de entrada (REST e MCP)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from estudos.pratica.aplicacao.duvidas import DuvidaListada
from estudos.pratica.dominio.duvida import OrigemDaDuvida


class DuvidaOut(BaseModel):
    duvida_id: UUID
    pergunta: str
    origem: OrigemDaDuvida
    origem_detalhe: str | None
    conceito_id: UUID | None
    conceito: str | None = Field(description="O nome do conceito ligado, se houver.")
    registrada_em: datetime
    resolvida_em: datetime | None
    entendimento: str | None = Field(description="O que o Rafael escreveu ao resolver.")
    descartada_em: datetime | None


def duvida_out(duvida: DuvidaListada) -> DuvidaOut:
    return DuvidaOut(
        duvida_id=duvida.duvida_id,
        pergunta=duvida.pergunta,
        origem=duvida.origem_tipo,
        origem_detalhe=duvida.origem_detalhe,
        conceito_id=duvida.conceito_id,
        conceito=duvida.conceito,
        registrada_em=duvida.registrada_em,
        resolvida_em=duvida.resolvida_em,
        entendimento=duvida.entendimento,
        descartada_em=duvida.descartada_em,
    )
