"""Caso de uso: iniciar a sessão de revisão do dia."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    ResumoDeConceito,
)
from estudos.pratica.aplicacao.portas import Agendador, RepositorioDeCards, RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Card
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


@dataclass(frozen=True)
class CardParaRevisar:
    """`previa` diz quanto tempo cada nota deixaria o card sem vencer (ADR 0032)."""

    card_id: CardId
    conceito_id: ConceitoId
    frente: str
    verso: str
    e_novo: bool
    previa: Mapping[Nota, timedelta]
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] = field(default_factory=dict)
    conceito: str = ""
    """O nome do conceito do card, para o Rafael saber de que assunto é."""


@dataclass(frozen=True)
class SessaoDeRevisao:
    """Os cards do dia: primeiro os vencidos, depois os novos que faltam para a meta.

    `novos_hoje` conta os cards novos já respondidos no dia, e `ha_mais_novos` diz se sobra
    algum fora desta sessão, para o Rafael continuar (ADR 0048).

    `aguardando` conta os cards que ainda vencem hoje, mais tarde (em geral os errados, que
    voltam em minutos); `proximo_vencimento` diz quando o primeiro deles vence.
    """

    dia_de_estudo: date
    vencidos: tuple[CardParaRevisar, ...]
    novos: tuple[CardParaRevisar, ...]
    novos_hoje: int
    meta_de_novos: int
    ha_mais_novos: bool
    aguardando: int = 0
    proximo_vencimento: datetime | None = None

    @property
    def cards(self) -> tuple[CardParaRevisar, ...]:
        return self.vencidos + self.novos


class IniciarSessao:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        revisoes: RepositorioDeRevisoes,
        agendador: Agendador,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._revisoes = revisoes
        self._agendador = agendador
        self._relogio = relogio
        self._parametros = parametros

    def executar(self, *, continuar: bool = False) -> SessaoDeRevisao:
        """Vencidos nunca são cortados; a meta vale só para cards novos (ADRs 0018 e 0048)."""
        agora = self._relogio.agora()
        dia = self._parametros.dia_de_estudo(agora)
        fim_do_dia = self._parametros.fim_do_dia_de_estudo(agora)

        vencidos = self._cards.listar_vencidos(agora=agora, fim_do_dia_de_estudo=fim_do_dia)
        ja_iniciados_hoje = self._revisoes.contar_novas_no_dia(dia)
        quantos = self._parametros.novos_da_sessao(
            iniciados_hoje=ja_iniciados_hoje, continuar=continuar
        )
        # Um a mais, só para saber se sobra algum.
        disponiveis = tuple(self._cards.listar_novos(limite=quantos + 1))
        novos = disponiveis[:quantos]
        aguardando = self._cards.vencimentos_aguardando(
            agora=agora, fim_do_dia_de_estudo=fim_do_dia
        )

        nomes = self._conceitos.resumos({c.conceito_id for c in (*vencidos, *novos)})

        return SessaoDeRevisao(
            dia_de_estudo=dia,
            vencidos=tuple(
                self._para_revisar(card, agora, nomes, e_novo=False) for card in vencidos
            ),
            novos=tuple(self._para_revisar(card, agora, nomes, e_novo=True) for card in novos),
            novos_hoje=ja_iniciados_hoje,
            meta_de_novos=self._parametros.meta_de_novos_por_dia,
            ha_mais_novos=len(disponiveis) > len(novos),
            aguardando=len(aguardando),
            proximo_vencimento=aguardando[0] if aguardando else None,
        )

    def _para_revisar(
        self,
        card: Card,
        agora: datetime,
        nomes: Mapping[ConceitoId, ResumoDeConceito],
        *,
        e_novo: bool,
    ) -> CardParaRevisar:
        agendas = self._agendador.previa(card.agenda, agora)
        return CardParaRevisar(
            card_id=card.id,
            conceito_id=card.conceito_id,
            frente=card.conteudo.frente,
            verso=card.conteudo.verso,
            e_novo=e_novo,
            tipo=card.tipo.value,
            detalhes=card.conteudo.detalhes,
            conceito=nomes[card.conceito_id].nome if card.conceito_id in nomes else "",
            previa={nota: agenda.vence_em - agora for nota, agenda in agendas.items()},
        )
