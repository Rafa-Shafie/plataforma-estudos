"""Rotas do lembrete de revisão (ADR 0055): a PWA liga e ajusta; a tarefa agendada envia.

Não há ferramenta MCP: o assistente não liga, não desliga nem manda aviso.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol

from fastapi import APIRouter
from pydantic import BaseModel

from estudos.pratica.aplicacao.lembrete import (
    ConsultarLembrete,
    DesligarLembrete,
    EnviarLembrete,
    LigarLembrete,
    MandarAvisoDeTeste,
    MudarHoraDoLembrete,
    ResultadoDaRodada,
)
from estudos.pratica.dominio.lembrete import InscricaoDeAviso


class CasosDeUsoDeLembrete(Protocol):
    def consultar_lembrete(self) -> ConsultarLembrete: ...

    def mudar_hora_do_lembrete(self) -> MudarHoraDoLembrete: ...

    def ligar_lembrete(self) -> LigarLembrete: ...

    def desligar_lembrete(self) -> DesligarLembrete: ...

    def mandar_aviso_de_teste(self) -> MandarAvisoDeTeste: ...

    def enviar_lembrete(self) -> EnviarLembrete: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeLembrete]]


class LembreteOut(BaseModel):
    chave_publica: str | None
    """A chave que o aparelho usa para se inscrever; `None` se o servidor não manda avisos."""
    hora: int
    aparelhos: int


class HoraIn(BaseModel):
    hora: int


class AparelhoIn(BaseModel):
    endereco: str
    chave_publica: str
    segredo: str


class EnderecoIn(BaseModel):
    endereco: str


class TesteOut(BaseModel):
    entregue: bool


class RodadaOut(BaseModel):
    resultado: ResultadoDaRodada
    aparelhos: int
    cards: int


def criar_router(
    transacao: Transacao, *, ao_fim_da_rodada: Callable[[], None] | None = None
) -> APIRouter:
    router = APIRouter(tags=["Prática"])

    @router.get("/lembrete")
    def consultar_lembrete() -> LembreteOut:
        with transacao() as casos:
            estado = casos.consultar_lembrete().executar()
        return LembreteOut(
            chave_publica=estado.chave_publica, hora=estado.hora, aparelhos=estado.aparelhos
        )

    @router.put("/lembrete", status_code=204)
    def mudar_hora_do_lembrete(pedido: HoraIn) -> None:
        with transacao() as casos:
            casos.mudar_hora_do_lembrete().executar(hora=pedido.hora)

    @router.post("/lembrete/aparelhos", status_code=204)
    def ligar_lembrete(aparelho: AparelhoIn) -> None:
        with transacao() as casos:
            casos.ligar_lembrete().executar(
                InscricaoDeAviso(
                    endereco=aparelho.endereco,
                    chave_publica=aparelho.chave_publica,
                    segredo=aparelho.segredo,
                )
            )

    @router.post("/lembrete/aparelhos/desligar", status_code=204)
    def desligar_lembrete(pedido: EnderecoIn) -> None:
        with transacao() as casos:
            casos.desligar_lembrete().executar(endereco=pedido.endereco)

    @router.post("/lembrete/aparelhos/testar")
    def mandar_aviso_de_teste(pedido: EnderecoIn) -> TesteOut:
        with transacao() as casos:
            return TesteOut(
                entregue=casos.mandar_aviso_de_teste().executar(endereco=pedido.endereco)
            )

    @router.post("/lembrete/enviar")
    def enviar_lembrete() -> RodadaOut:
        """Chamada de hora em hora pela tarefa agendada; no máximo um aviso por dia."""
        with transacao() as casos:
            rodada = casos.enviar_lembrete().executar()
        if ao_fim_da_rodada is not None:
            ao_fim_da_rodada()
        return RodadaOut(resultado=rodada.resultado, aparelhos=rodada.aparelhos, cards=rodada.cards)

    return router
