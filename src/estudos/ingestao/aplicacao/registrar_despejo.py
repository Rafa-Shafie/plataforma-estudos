"""Caso de uso: guardar o despejo e criar as propostas que saíram dele (ADR 0029).

Tudo na transação de quem chama: ou entra tudo, ou nada. Quem aprova é o Rafael, na PWA, ou a
aprovação automática que ele ligou (ADR 0042).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ComandosDeConceitos,
    ConceitoId,
    NivelDoConceito,
    PropostaDeConceito,
)
from estudos.ingestao.aplicacao.erros import DespejoGrandeDemais
from estudos.ingestao.aplicacao.portas import CalendarioDeEstudo, RepositorioDeDespejos
from estudos.ingestao.contratos.despejo import DespejoId
from estudos.ingestao.dominio.despejo import Despejo, impressao_do_texto, validar_texto
from estudos.pratica.contratos.card import (
    CardId,
    CardProposto,
    CardRetido,
    ComandosDeCards,
    OrigemDoCard,
)

MAXIMO_DE_CONCEITOS_NOVOS = 15
MAXIMO_DE_CARDS_POR_DESPEJO = 40


@dataclass(frozen=True)
class ConceitoNovoDoDespejo:
    nome: str
    cards: tuple[CardProposto, ...]
    area: str | None = None
    nivel: NivelDoConceito | None = None


@dataclass(frozen=True)
class CardsParaConceito:
    """Cards para um conceito que já existe."""

    conceito_id: ConceitoId
    cards: tuple[CardProposto, ...]


@dataclass(frozen=True)
class DespejoRegistrado:
    despejo_id: DespejoId
    ja_registrado: bool
    """O mesmo texto já tinha entrado hoje: nada novo foi criado."""
    conceito_ids: tuple[ConceitoId, ...]
    card_ids: tuple[CardId, ...]
    frentes_repetidas: tuple[str, ...] = ()
    conceitos_reaproveitados: tuple[PropostaDeConceito, ...] = ()
    """Pedidos como novos, mas já existiam: os cards foram para eles (ADR 0040)."""
    aprovados: tuple[CardId, ...] = ()
    """Entraram direto na revisão (ADR 0042)."""
    retidos: tuple[CardRetido, ...] = ()
    aguardando: tuple[CardId, ...] = ()
    """Esperam um segundo modelo conferir antes de entrar (ADR 0046)."""


class RegistrarDespejo:
    def __init__(
        self,
        *,
        despejos: RepositorioDeDespejos,
        calendario: CalendarioDeEstudo,
        conceitos: ComandosDeConceitos,
        cards: ComandosDeCards,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._despejos = despejos
        self._calendario = calendario
        self._conceitos = conceitos
        self._cards = cards
        self._ids = ids
        self._relogio = relogio

    def executar(
        self,
        *,
        texto: str,
        conceitos_novos: Sequence[ConceitoNovoDoDespejo] = (),
        cards_para_conceitos: Sequence[CardsParaConceito] = (),
    ) -> DespejoRegistrado:
        limpo = validar_texto(texto)
        _exigir_dentro_do_limite(conceitos_novos, cards_para_conceitos)

        agora = self._relogio.agora()
        dia = self._calendario.dia_de_estudo(agora)
        anterior = self._despejos.obter_do_dia(
            dia_de_estudo=dia, impressao=impressao_do_texto(limpo)
        )
        if anterior is not None:
            return DespejoRegistrado(
                despejo_id=anterior.id,
                ja_registrado=True,
                conceito_ids=anterior.conceito_ids,
                card_ids=anterior.card_ids,
            )

        conceito_ids: list[ConceitoId] = []
        reaproveitados: dict[ConceitoId, PropostaDeConceito] = {}
        lotes: list[CardsParaConceito] = []
        for novo in conceitos_novos:
            proposta = self._conceitos.propor_sem_repetir(
                nome=novo.nome, area=novo.area, nivel=novo.nivel
            )
            if not proposta.reaproveitado:
                conceito_ids.append(proposta.conceito_id)
            elif proposta.conceito_id not in conceito_ids:
                # Repetido dentro do próprio despejo não é aviso: ele acabou de nascer.
                reaproveitados[proposta.conceito_id] = proposta
            lotes.append(CardsParaConceito(conceito_id=proposta.conceito_id, cards=novo.cards))
        lotes.extend(cards_para_conceitos)

        card_ids: list[CardId] = []
        repetidas: list[str] = []
        aprovados: list[CardId] = []
        retidos: list[CardRetido] = []
        aguardando: list[CardId] = []
        for lote in lotes:
            propostos = self._cards.propor_sem_repetir(
                conceito_id=lote.conceito_id, cards=lote.cards, origem=OrigemDoCard.DESPEJO
            )
            card_ids.extend(propostos.card_ids)
            repetidas.extend(propostos.frentes_repetidas)
            aprovados.extend(propostos.aprovados)
            retidos.extend(propostos.retidos)
            aguardando.extend(propostos.aguardando)

        despejo = Despejo(
            id=DespejoId(self._ids.novo()),
            texto=limpo,
            dia_de_estudo=dia,
            registrado_em=agora,
            conceito_ids=tuple(conceito_ids),
            card_ids=tuple(card_ids),
        )
        self._despejos.salvar(despejo)
        return DespejoRegistrado(
            despejo_id=despejo.id,
            ja_registrado=False,
            conceito_ids=despejo.conceito_ids,
            card_ids=despejo.card_ids,
            frentes_repetidas=tuple(repetidas),
            conceitos_reaproveitados=tuple(reaproveitados.values()),
            aprovados=tuple(aprovados),
            retidos=tuple(retidos),
            aguardando=tuple(aguardando),
        )


def _exigir_dentro_do_limite(
    conceitos_novos: Sequence[ConceitoNovoDoDespejo],
    cards_para_conceitos: Sequence[CardsParaConceito],
) -> None:
    if len(conceitos_novos) > MAXIMO_DE_CONCEITOS_NOVOS:
        raise DespejoGrandeDemais(
            f"São no máximo {MAXIMO_DE_CONCEITOS_NOVOS} conceitos novos por despejo."
        )
    total = sum(len(novo.cards) for novo in conceitos_novos)
    total += sum(len(lote.cards) for lote in cards_para_conceitos)
    if total > MAXIMO_DE_CARDS_POR_DESPEJO:
        raise DespejoGrandeDemais(f"São no máximo {MAXIMO_DE_CARDS_POR_DESPEJO} cards por despejo.")
