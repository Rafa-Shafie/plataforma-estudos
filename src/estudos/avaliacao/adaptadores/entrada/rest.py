"""Rota REST de Avaliação: o Progresso (ADR 0049). Só traduz; as contas são do caso de uso."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from datetime import date
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from estudos.avaliacao.aplicacao.consultar_erros import CadernoDeErros, ConsultarErros
from estudos.avaliacao.aplicacao.consultar_evidencia import ConsultarEvidencia
from estudos.avaliacao.aplicacao.consultar_progresso import (
    ConsultarProgresso,
    Enganos,
    Progresso,
)
from estudos.avaliacao.aplicacao.consultar_retrospectiva import (
    ConsultarRetrospectiva,
    Retrospectiva,
)
from estudos.avaliacao.aplicacao.medidas import AproveitamentoDeArea
from estudos.avaliacao.dominio.evidencia import NivelDeEvidencia
from estudos.avaliacao.dominio.progresso import Aproveitamento, Faixa, Recorte, Volume
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.contratos.tentativa import TipoDeErro


class CasosDeUsoDeAvaliacao(Protocol):
    def consultar_erros(self) -> ConsultarErros: ...

    def consultar_evidencia(self) -> ConsultarEvidencia: ...

    def consultar_progresso(self) -> ConsultarProgresso: ...

    def consultar_retrospectiva(self) -> ConsultarRetrospectiva: ...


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
    retrospectiva_do_ano: int | None = Field(
        description="O ano da retrospectiva, enquanto ela está aberta (de 15/12 a 15/01)."
    )


class MesDeRevisaoOut(BaseModel):
    mes: int = Field(description="De 1 (janeiro) a 12.")
    respostas: int
    cards: int


class RetrospectivaOut(BaseModel):
    ano: int
    em_epoca: bool
    volume: VolumeOut
    dias_com_revisao: int
    primeiro_dia: date | None
    ultimo_dia: date | None
    meses: list[MesDeRevisaoOut]
    notas: NotasOut
    geral: AproveitamentoOut
    onde_foi_melhor: list[AreaOut]
    pede_atencao: list[AreaOut]
    conceitos_revisados: int
    confianca: list[ConfiancaOut]
    achava_que_sabia: int
    achava_que_nao: int


class ErrosDoTipoOut(BaseModel):
    tipo: TipoDeErro | None = Field(description="Nada: errou sem dizer o tipo.")
    erros: int


class PadraoDeErroOut(BaseModel):
    tipo: TipoDeErro
    conceitos: list[str]
    erros: int


class ErrosDoConceitoOut(BaseModel):
    conceito_id: UUID
    nome: str
    questoes: int
    erros: int


class CadernoDeErrosOut(BaseModel):
    desde: date
    questoes: int
    erros: int
    tipos: list[ErrosDoTipoOut]
    padroes: list[PadraoDeErroOut]
    conceitos: list[ErrosDoConceitoOut]


class EvidenciaDoConceitoOut(BaseModel):
    conceito_id: UUID
    nivel: NivelDeEvidencia
    respostas: int = Field(description="Respostas e tentativas confirmadas.")
    dias: int


class PrerequisitoComDificuldadeOut(BaseModel):
    conceito_id: UUID
    nome: str
    errei: int
    dificil: int
    base_para: list[str]


def _caderno_out(caderno: CadernoDeErros) -> CadernoDeErrosOut:
    return CadernoDeErrosOut(
        desde=caderno.desde,
        questoes=caderno.questoes,
        erros=caderno.erros,
        tipos=[ErrosDoTipoOut(tipo=t.tipo, erros=t.erros) for t in caderno.tipos],
        padroes=[
            PadraoDeErroOut(tipo=p.tipo, conceitos=list(p.conceitos), erros=p.erros)
            for p in caderno.padroes
        ],
        conceitos=[
            ErrosDoConceitoOut(
                conceito_id=c.conceito_id, nome=c.nome, questoes=c.questoes, erros=c.erros
            )
            for c in caderno.conceitos
        ],
    )


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Avaliação"])

    @router.get("/progresso")
    def consultar_progresso(recorte: Recorte = Recorte.MES) -> ProgressoOut:
        """Quanto foi revisado e como foi (ADR 0049). Nunca traz a resposta de um card."""
        with transacao() as casos:
            progresso = casos.consultar_progresso().executar(recorte=recorte)
        return _progresso_out(progresso)

    @router.get("/retrospectiva")
    def consultar_retrospectiva(ano: int | None = None) -> RetrospectivaOut:
        """O ano em revisão. Sem `ano`, o da época da retrospectiva ou, fora dela, o corrente."""
        with transacao() as casos:
            retrospectiva = casos.consultar_retrospectiva().executar(ano=ano)
        return _retrospectiva_out(retrospectiva)

    @router.get("/erros")
    def consultar_erros() -> CadernoDeErrosOut:
        """O caderno de erros dos últimos 90 dias: tipos, padrões e conceitos (ADR 0054)."""
        with transacao() as casos:
            caderno = casos.consultar_erros().executar()
        return _caderno_out(caderno)

    @router.get("/evidencia")
    def consultar_evidencia(
        conceito_id: Annotated[list[UUID] | None, Query(max_length=200)] = None,
    ) -> list[EvidenciaDoConceitoOut]:
        """O nível de evidência de cada conceito pedido (ADR 0062). Não é o domínio."""
        with transacao() as casos:
            achados = casos.consultar_evidencia().dos_conceitos(
                [ConceitoId(i) for i in conceito_id or []]
            )
        return [
            EvidenciaDoConceitoOut(
                conceito_id=a.conceito_id,
                nivel=a.evidencia.nivel,
                respostas=a.evidencia.respostas,
                dias=a.evidencia.dias,
            )
            for a in achados
        ]

    @router.get("/prerequisitos-com-dificuldade")
    def consultar_prerequisitos_com_dificuldade() -> list[PrerequisitoComDificuldadeOut]:
        """Pré-requisitos com "errei" ou "difícil" nos últimos 30 dias (ADR 0062)."""
        with transacao() as casos:
            achados = casos.consultar_evidencia().prerequisitos_com_dificuldade()
        return [
            PrerequisitoComDificuldadeOut(
                conceito_id=a.conceito_id,
                nome=a.nome,
                errei=a.errei,
                dificil=a.dificil,
                base_para=list(a.base_para),
            )
            for a in achados
        ]

    return router


def _retrospectiva_out(retro: Retrospectiva) -> RetrospectivaOut:
    return RetrospectivaOut(
        ano=retro.ano,
        em_epoca=retro.em_epoca,
        volume=_volume(retro.volume),
        dias_com_revisao=retro.dias_com_revisao,
        primeiro_dia=retro.primeiro_dia,
        ultimo_dia=retro.ultimo_dia,
        meses=[
            MesDeRevisaoOut(mes=m.mes, respostas=m.respostas, cards=m.cards) for m in retro.meses
        ],
        notas=_notas(retro.notas),
        geral=_aproveitamento(retro.geral),
        onde_foi_melhor=[_area(a) for a in retro.onde_foi_melhor],
        pede_atencao=[_area(a) for a in retro.pede_atencao],
        conceitos_revisados=retro.conceitos_revisados,
        confianca=[
            ConfiancaOut(confianca=c.confianca, aproveitamento=_aproveitamento(c.aproveitamento))
            for c in retro.confianca
        ],
        achava_que_sabia=retro.achava_que_sabia,
        achava_que_nao=retro.achava_que_nao,
    )


def _notas(notas: Mapping[Nota, int]) -> NotasOut:
    return NotasOut(
        errei=notas[Nota.ERREI],
        dificil=notas[Nota.DIFICIL],
        bom=notas[Nota.BOM],
        facil=notas[Nota.FACIL],
    )


def _area(area: AproveitamentoDeArea) -> AreaOut:
    return AreaOut(area=area.area, aproveitamento=_aproveitamento(area.aproveitamento))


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
        notas=_notas(progresso.notas),
        geral=_aproveitamento(progresso.geral),
        areas=[_area(a) for a in progresso.areas],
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
        retrospectiva_do_ano=progresso.retrospectiva_do_ano,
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
