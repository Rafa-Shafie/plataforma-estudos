"""Rota REST de Avaliação: o Progresso (ADR 0049). Só traduz; as contas são do caso de uso."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import date
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from estudos.avaliacao.aplicacao.consultar_progresso import (
    ConsultarProgresso,
    Enganos,
    Progresso,
)
from estudos.avaliacao.dominio.progresso import Aproveitamento, Faixa, Recorte, Volume
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota


class CasosDeUsoDeAvaliacao(Protocol):
    def consultar_progresso(self) -> ConsultarProgresso: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeAvaliacao]]


class VolumeOut(BaseModel):
    respostas: int
    cards: int
    novos: int


class VolumesOut(BaseModel):
    hoje: VolumeOut
    semana: VolumeOut
    mes: VolumeOut
    ano: VolumeOut


class DiaDeRevisaoOut(BaseModel):
    dia: date
    respostas: int
    cards: int


class NotasOut(BaseModel):
    errei: int
    dificil: int
    bom: int
    facil: int


class AproveitamentoOut(BaseModel):
    acertos: int
    respostas: int
    percentual: int | None
    faixa: Faixa


class AreaOut(BaseModel):
    area: str | None
    aproveitamento: AproveitamentoOut


class ConceitoMedidoOut(BaseModel):
    conceito_id: UUID
    nome: str
    area: str | None
    aproveitamento: AproveitamentoOut


class ConfiancaOut(BaseModel):
    confianca: Confianca
    aproveitamento: AproveitamentoOut


class EnganoOut(BaseModel):
    card_id: UUID
    frente: str
    conceito: str
    dia: date
    confianca: Confianca
    nota: Nota


class EnganosOut(BaseModel):
    total: int
    itens: list[EnganoOut]


class ProgressoOut(BaseModel):
    hoje: date
    meta_de_novos: int
    volumes: VolumesOut
    ultimos_dias: list[DiaDeRevisaoOut]
    recorte: Recorte
    notas: NotasOut
    geral: AproveitamentoOut
    areas: list[AreaOut]
    conceitos: list[ConceitoMedidoOut]
    confianca: list[ConfiancaOut]
    sem_confianca: int
    achava_que_sabia: EnganosOut
    achava_que_nao: EnganosOut


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Avaliação"])

    @router.get("/progresso")
    def consultar_progresso(recorte: Recorte = Recorte.MES) -> ProgressoOut:
        """Quanto foi revisado e como foi (ADR 0049). Nunca traz a resposta de um card."""
        with transacao() as casos:
            progresso = casos.consultar_progresso().executar(recorte=recorte)
        return _progresso_out(progresso)

    return router


def _progresso_out(progresso: Progresso) -> ProgressoOut:
    volumes = progresso.volumes
    return ProgressoOut(
        hoje=progresso.hoje,
        meta_de_novos=progresso.meta_de_novos,
        volumes=VolumesOut(
            hoje=_volume(volumes.hoje),
            semana=_volume(volumes.semana),
            mes=_volume(volumes.mes),
            ano=_volume(volumes.ano),
        ),
        ultimos_dias=[
            DiaDeRevisaoOut(dia=d.dia, respostas=d.respostas, cards=d.cards)
            for d in progresso.ultimos_dias
        ],
        recorte=progresso.recorte,
        notas=NotasOut(
            errei=progresso.notas[Nota.ERREI],
            dificil=progresso.notas[Nota.DIFICIL],
            bom=progresso.notas[Nota.BOM],
            facil=progresso.notas[Nota.FACIL],
        ),
        geral=_aproveitamento(progresso.geral),
        areas=[
            AreaOut(area=a.area, aproveitamento=_aproveitamento(a.aproveitamento))
            for a in progresso.areas
        ],
        conceitos=[
            ConceitoMedidoOut(
                conceito_id=c.conceito_id,
                nome=c.nome,
                area=c.area,
                aproveitamento=_aproveitamento(c.aproveitamento),
            )
            for c in progresso.conceitos
        ],
        confianca=[
            ConfiancaOut(confianca=c.confianca, aproveitamento=_aproveitamento(c.aproveitamento))
            for c in progresso.confianca
        ],
        sem_confianca=progresso.sem_confianca,
        achava_que_sabia=_enganos(progresso.achava_que_sabia),
        achava_que_nao=_enganos(progresso.achava_que_nao),
    )


def _volume(volume: Volume) -> VolumeOut:
    return VolumeOut(respostas=volume.respostas, cards=volume.cards, novos=volume.novos)


def _aproveitamento(medido: Aproveitamento) -> AproveitamentoOut:
    return AproveitamentoOut(
        acertos=medido.acertos,
        respostas=medido.respostas,
        percentual=medido.percentual,
        faixa=medido.faixa,
    )


def _enganos(enganos: Enganos) -> EnganosOut:
    return EnganosOut(
        total=enganos.total,
        itens=[
            EnganoOut(
                card_id=e.card_id,
                frente=e.frente,
                conceito=e.conceito,
                dia=e.dia,
                confianca=e.confianca,
                nota=e.nota,
            )
            for e in enganos.itens
        ],
    )
