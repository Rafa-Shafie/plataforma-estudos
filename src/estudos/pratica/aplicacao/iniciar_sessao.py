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
from estudos.conhecimento.contratos.espaco import ConsultaDeEspacos, EspacoId
from estudos.conhecimento.contratos.prerequisito import ConsultaDePrerequisitos
from estudos.pratica.aplicacao.aquecimento import Atencao, MontarAquecimento
from estudos.pratica.aplicacao.filas_dos_espacos import SepararPorEspaco
from estudos.pratica.aplicacao.portas import (
    Agendador,
    RepositorioDeCards,
    RepositorioDeRevisoes,
    RepositorioDeTentativas,
)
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
    atencao: tuple[Atencao, ...] = ()
    """Os pré-requisitos do conceito que pedem aviso (ADR 0062). Não bloqueia nada."""


@dataclass(frozen=True)
class SessaoDeRevisao:
    """Os cards do dia: primeiro os vencidos, depois os novos que faltam para a meta.

    São todos de um espaço só (ADR 0064). Com áreas em foco, os novos são só delas (ADR 0059).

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
    aquecimento: tuple[CardParaRevisar, ...] = ()
    """Até 5 cards de pré-requisitos, para antes da fila; pode ser pulado (ADR 0062)."""

    @property
    def cards(self) -> tuple[CardParaRevisar, ...]:
        return self.vencidos + self.novos


class IniciarSessao:
    def __init__(
        self,
        *,
        filas: SepararPorEspaco,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        espacos: ConsultaDeEspacos,
        revisoes: RepositorioDeRevisoes,
        prerequisitos: ConsultaDePrerequisitos,
        tentativas: RepositorioDeTentativas,
        agendador: Agendador,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._filas = filas
        self._conceitos = conceitos
        self._agendador = agendador
        self._relogio = relogio
        self._parametros = parametros
        self._aquecimento = MontarAquecimento(
            cards=cards,
            revisoes=revisoes,
            tentativas=tentativas,
            prerequisitos=prerequisitos,
            conceitos=conceitos,
            espacos=espacos,
        )

    def executar(
        self, *, espaco_id: EspacoId | None = None, continuar: bool = False
    ) -> SessaoDeRevisao:
        """A sessão de um espaço; sem dizer qual, a do padrão (ADR 0064).

        Vencidos nunca são cortados; a meta vale só para cards novos (ADRs 0018 e 0048).
        """
        agora = self._relogio.agora()
        dia = self._parametros.dia_de_estudo(agora)
        fila = self._filas.do_espaco(espaco_id)
        vencidos = fila.vencidos
        novos = fila.novos_da_sessao(continuar=continuar)

        aquecimento = self._aquecimento.executar(
            fila=(*vencidos, *novos),
            dia=dia,
            espaco_id=fila.espaco.espaco_id,
            ja_feitos=fila.aquecimentos_hoje,
        )

        nomes = self._conceitos.resumos(
            {c.conceito_id for c in (*vencidos, *novos, *aquecimento.cards)}
        )

        return SessaoDeRevisao(
            dia_de_estudo=dia,
            aquecimento=tuple(
                self._para_revisar(card, agora, nomes, e_novo=False) for card in aquecimento.cards
            ),
            vencidos=tuple(
                self._para_revisar(
                    card,
                    agora,
                    nomes,
                    e_novo=False,
                    atencao=aquecimento.atencoes.get(card.conceito_id, ()),
                )
                for card in vencidos
            ),
            novos=tuple(
                self._para_revisar(
                    card,
                    agora,
                    nomes,
                    e_novo=True,
                    atencao=aquecimento.atencoes.get(card.conceito_id, ()),
                )
                for card in novos
            ),
            novos_hoje=fila.novos_hoje,
            meta_de_novos=fila.meta,
            ha_mais_novos=len(fila.novos) > len(novos),
            aguardando=len(fila.aguardando),
            proximo_vencimento=_vence_em(fila.aguardando[0]) if fila.aguardando else None,
        )

    def _para_revisar(
        self,
        card: Card,
        agora: datetime,
        nomes: Mapping[ConceitoId, ResumoDeConceito],
        *,
        e_novo: bool,
        atencao: tuple[Atencao, ...] = (),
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
            atencao=atencao,
        )


def _vence_em(card: Card) -> datetime | None:
    return None if card.agenda is None else card.agenda.vence_em
