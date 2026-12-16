"""Como uma tentativa aparece nas duas portas de entrada (REST e MCP)."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field

from estudos.pratica.aplicacao.tentativas import TentativaListada
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TipoDeErro
from estudos.pratica.dominio.tentativa import SituacaoDaTentativa


class TentativaOut(BaseModel):
    tentativa_id: UUID
    fonte: Fonte
    atividade: str
    questao: int
    feita_em: date
    conceito_id: UUID
    conceito: str | None
    conceito_aprovado: bool = Field(description="Sem o conceito aprovado, não dá para confirmar.")
    acertou: bool
    tipo_de_erro: TipoDeErro | None
    confianca: Confianca | None
    situacao: SituacaoDaTentativa


def tentativa_out(tentativa: TentativaListada) -> TentativaOut:
    return TentativaOut(
        tentativa_id=tentativa.tentativa_id,
        fonte=tentativa.fonte,
        atividade=tentativa.atividade,
        questao=tentativa.questao,
        feita_em=tentativa.feita_em,
        conceito_id=tentativa.conceito_id,
        conceito=tentativa.conceito,
        conceito_aprovado=tentativa.conceito_aprovado,
        acertou=tentativa.acertou,
        tipo_de_erro=tentativa.tipo_de_erro,
        confianca=tentativa.confianca,
        situacao=tentativa.situacao,
    )
