"""Caso de uso: iniciar a sessão de revisão do dia."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    ResumoDeConceito,
)
from estudos.conhecimento.contratos.prerequisito import ConsultaDePrerequisitos
from estudos.curriculo.contratos.curso import ConsultaDeCursos
from estudos.pratica.aplicacao.aquecimento import Atencao, MontarAquecimento
from estudos.pratica.aplicacao.foco import foco_do_momento
from estudos.pratica.aplicacao.portas import (
    Agendador,
    RepositorioDeCards,
    RepositorioDeRevisoes,
    RepositorioDeTentativas,
    RepositorioDoFoco,
)
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Card, SituacaoDoCard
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

    Com áreas em foco, os novos são só delas (ADR 0059).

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
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        revisoes: RepositorioDeRevisoes,
        foco: RepositorioDoFoco,
        cursos: ConsultaDeCursos,
        prerequisitos: ConsultaDePrerequisitos,
        tentativas: RepositorioDeTentativas,
        agendador: Agendador,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._revisoes = revisoes
        self._foco = foco
        self._cursos = cursos
        self._agendador = agendador
        self._relogio = relogio
        self._parametros = parametros
        self._aquecimento = MontarAquecimento(
            cards=cards,
            revisoes=revisoes,
            tentativas=tentativas,
            prerequisitos=prerequisitos,
            conceitos=conceitos,
        )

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
        novos, ha_mais_novos = self._novos(quantos, continuar=continuar)
        aguardando = self._cards.vencimentos_aguardando(
            agora=agora, fim_do_dia_de_estudo=fim_do_dia
        )

        aquecimento = self._aquecimento.executar(fila=(*vencidos, *novos), dia=dia)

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
            novos_hoje=ja_iniciados_hoje,
            meta_de_novos=self._parametros.meta_de_novos_por_dia,
            ha_mais_novos=ha_mais_novos,
            aguardando=len(aguardando),
            proximo_vencimento=aguardando[0] if aguardando else None,
        )

    def _novos(self, quantos: int, *, continuar: bool) -> tuple[Sequence[Card], bool]:
        """Os cards novos da sessão, e se sobra algum fora dela.

        Com foco, só os das áreas dele. Os de fora esperam o Rafael continuar, e aí vêm um por
        vez, depois dos do foco (ADR 0059).
        """
        foco = foco_do_momento(self._foco, self._cursos)
        if not foco.ligado:
            # Um a mais, só para saber se sobra algum.
            disponiveis = self._cards.listar_novos(limite=quantos + 1)
            return disponiveis[:quantos], len(disponiveis) > quantos

        todos = [
            card
            for card in self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
            if card.e_novo
        ]
        resumos = self._conceitos.resumos({card.conceito_id for card in todos})
        areas = {conceito_id: resumo.area for conceito_id, resumo in resumos.items()}
        no_foco = [
            card for card in todos if foco.inclui(card.conceito_id, areas.get(card.conceito_id))
        ]
        novos = no_foco[:quantos]
        if continuar and not novos:
            novos = todos[:1]
        return novos, len(todos) > len(novos)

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
