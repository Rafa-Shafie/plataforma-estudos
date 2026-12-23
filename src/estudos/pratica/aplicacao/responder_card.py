"""Caso de uso: o Rafael responde um card e a agenda dele é atualizada."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from estudos.compartilhado.evento import PublicadorDeEventos
from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.pratica.aplicacao.erros import CardNaoEncontrado
from estudos.pratica.aplicacao.portas import (
    Agendador,
    RepositorioDeCards,
    RepositorioDeRevisoes,
)
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


@dataclass(frozen=True)
class ResultadoDaResposta:
    revisao_id: RevisaoId
    vence_em: datetime


class ResponderCard:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        revisoes: RepositorioDeRevisoes,
        agendador: Agendador,
        publicador: PublicadorDeEventos,
        ids: GeradorDeIds,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._cards = cards
        self._revisoes = revisoes
        self._agendador = agendador
        self._publicador = publicador
        self._ids = ids
        self._relogio = relogio
        self._parametros = parametros

    def executar(
        self,
        *,
        card_id: CardId,
        nota: Nota,
        confianca: Confianca | None = None,
        aquecimento: bool = False,
    ) -> ResultadoDaResposta:
        """`confianca` é a marcada antes de revelar; o Rafael pode pular (ADR 0037)."""
        card = self._cards.obter(card_id)
        if card is None:
            raise CardNaoEncontrado(card_id)

        agora = self._relogio.agora()
        nova_agenda = self._agendador.agendar(card.agenda, nota, agora)
        revisao = card.responder(
            revisao_id=RevisaoId(self._ids.novo()),
            nota=nota,
            nova_agenda=nova_agenda,
            instante=agora,
            dia_de_estudo=self._parametros.dia_de_estudo(agora),
            confianca=confianca,
            aquecimento=aquecimento,
        )

        self._cards.salvar(card)
        self._revisoes.registrar(revisao)
        self._publicador.publicar(card.retirar_eventos())
        return ResultadoDaResposta(revisao_id=revisao.id, vence_em=nova_agenda.vence_em)
