"""Casos de uso da aprovação automática (ADR 0042).

Ligar, desligar e desfazer são atos do Rafael, só na PWA. `AplicarPolitica` é chamada logo
depois que um assistente propõe: com a política desligada, não faz nada.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from estudos.compartilhado.relogio import Relogio
from estudos.compartilhado.texto import mais_parecido
from estudos.conhecimento.contratos.conceito import (
    ComandosDeConceitos,
    ConceitoId,
    ConsultaDeConceitos,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from estudos.pratica.contratos.card import CardId, CardRetido
from estudos.pratica.dominio.card import Aprovacao, Aprovador, Card, SituacaoDoCard
from estudos.pratica.dominio.conferencia import Veredito
from estudos.pratica.dominio.politica_de_aprovacao import (
    SEMELHANCA_QUE_SEGURA_O_NOME,
    VERSAO_DA_POLITICA,
    PoliticaDeAprovacao,
    motivos_para_segurar,
)

SOZINHOS = (Aprovador.POLITICA, Aprovador.CONFERENCIA)
DIAS_DO_QUE_ENTROU_SOZINHO = 7
MAXIMO_DO_QUE_ENTROU_SOZINHO = 100


@dataclass(frozen=True)
class ResultadoDaPolitica:
    aprovados: tuple[CardId, ...] = ()
    retidos: tuple[CardRetido, ...] = ()
    aguardando: tuple[CardId, ...] = ()
    """Passaram nas conferências e esperam o segundo modelo (ADR 0046)."""


class AplicarPolitica:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        comandos: ComandosDeConceitos,
        politica: RepositorioDaPolitica,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._comandos = comandos
        self._politica = politica
        self._relogio = relogio

    def executar(
        self,
        *,
        conceito_id: ConceitoId,
        card_ids: Sequence[CardId],
        duvidosos: Collection[CardId] = (),
    ) -> ResultadoDaPolitica:
        """Decide sobre cards recém-propostos de um conceito: entram ou ficam, com o motivo."""
        politica = self._politica.obter()
        if not card_ids or not politica.ligada:
            return ResultadoDaPolitica()
        resumo = self._conceitos.resumos([conceito_id])[conceito_id]
        novo = resumo.situacao is SituacaoDeAprovacao.PROPOSTO
        nome_parecido = None
        if novo:
            nome_parecido = mais_parecido(
                resumo.nome,
                (r.nome for r in self._conceitos.buscar("") if r.conceito_id != conceito_id),
                a_partir_de=SEMELHANCA_QUE_SEGURA_O_NOME,
            )

        frentes = self._frentes_ja_conhecidas(conceito_id, fora=set(card_ids))
        aprovacao = Aprovacao(
            em=self._relogio.agora(),
            por=Aprovador.POLITICA,
            versao_da_politica=VERSAO_DA_POLITICA,
        )
        aprovados: list[CardId] = []
        retidos: list[CardRetido] = []
        aguardando: list[CardId] = []
        for card_id in card_ids:
            card = self._cards.obter(card_id)
            assert card is not None, "o card acabou de ser proposto nesta transação"
            motivos = motivos_para_segurar(
                frente=card.conteudo.frente,
                verso=card.conteudo.verso,
                outras_frentes=frentes,
                nome_parecido=nome_parecido,
                duvidoso=card_id in duvidosos,
            )
            # Duas parecidas no mesmo pedido: a primeira entra, a segunda espera.
            frentes.append(card.conteudo.frente)
            if motivos:
                motivo = " ".join(motivos)
                card.segurar(motivo)
                retidos.append(CardRetido(card_id=card_id, motivo=motivo))
            elif politica.conferencia:
                card.aguardar_conferencia()
                aguardando.append(card_id)
            else:
                card.aprovar(aprovacao)
                aprovados.append(card_id)
            self._cards.salvar(card)

        # O conceito novo entra junto quando pelo menos um card dele entra.
        if novo and aprovados:
            self._comandos.aprovar(conceito_id)
        return ResultadoDaPolitica(
            aprovados=tuple(aprovados), retidos=tuple(retidos), aguardando=tuple(aguardando)
        )

    def _frentes_ja_conhecidas(self, conceito_id: ConceitoId, *, fora: set[CardId]) -> list[str]:
        """O que o conceito já tem, em qualquer situação, e o que os cards diziam antes."""
        frentes = [
            card.conteudo.frente
            for situacao in SituacaoDoCard
            for card in self._cards.listar_do_conceito(conceito_id=conceito_id, situacao=situacao)
            if card.id not in fora
        ]
        frentes.extend(
            versao.conteudo.frente for versao in self._cards.versoes_do_conceito(conceito_id)
        )
        return frentes


class MudarAprovacaoAutomatica:
    def __init__(self, *, politica: RepositorioDaPolitica, relogio: Relogio) -> None:
        self._politica = politica
        self._relogio = relogio

    def executar(self, *, ligada: bool, conferencia: bool | None = None) -> None:
        """`conferencia` em branco deixa o segundo interruptor como está."""
        atual = self._politica.obter()
        if conferencia is None:
            conferencia = atual.conferencia
        if (atual.ligada, atual.conferencia) != (ligada, conferencia):
            self._politica.salvar(
                PoliticaDeAprovacao(
                    ligada=ligada, mudada_em=self._relogio.agora(), conferencia=conferencia
                )
            )


@dataclass(frozen=True)
class ConferenciaDaEntrada:
    """O que o segundo modelo disse do card, e o que ele dizia antes, se foi corrigido."""

    veredito: Veredito
    motivo: str
    modelo: str
    antes_frente: str | None = None
    antes_verso: str | None = None


@dataclass(frozen=True)
class EntradaAutomatica:
    card_id: CardId
    conceito_id: ConceitoId
    conceito: str
    area: str | None
    frente: str
    verso: str
    entrou_em: datetime
    conferencia: ConferenciaDaEntrada | None = None


@dataclass(frozen=True)
class LoteAprovado:
    aprovado_em: datetime
    nao_vistos: int
    """Quantos do lote ainda não foram respondidos: são os que dá para devolver à fila."""


@dataclass(frozen=True)
class PainelDaAutomacao:
    ligada: bool
    mudada_em: datetime | None
    entraram: tuple[EntradaAutomatica, ...]
    """O que entrou sozinho nos últimos dias, do mais novo ao mais antigo."""
    lote: LoteAprovado | None
    conferencia: bool = False
    esperando_conferencia: int = 0


class ConsultarAutomacao:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        politica: RepositorioDaPolitica,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._politica = politica
        self._relogio = relogio

    def executar(self) -> PainelDaAutomacao:
        politica = self._politica.obter()
        ativos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
        desde = self._relogio.agora() - timedelta(days=DIAS_DO_QUE_ENTROU_SOZINHO)
        recentes = sorted(
            (c for c in ativos if any(_entrou_por(c, por, desde=desde) for por in SOZINHOS)),
            key=lambda c: (_quando(c), c.criado_em, c.id),
            reverse=True,
        )[:MAXIMO_DO_QUE_ENTROU_SOZINHO]
        resumos = self._conceitos.resumos({card.conceito_id for card in recentes})
        entraram = []
        for card in recentes:
            resumo = resumos.get(card.conceito_id)
            entraram.append(
                EntradaAutomatica(
                    card_id=card.id,
                    conceito_id=card.conceito_id,
                    conceito=resumo.nome if resumo else "",
                    area=resumo.area if resumo else None,
                    frente=card.conteudo.frente,
                    verso=card.conteudo.verso,
                    entrou_em=_quando(card),
                    conferencia=self._conferencia_de(card),
                )
            )
        do_lote = _ultimo_lote(ativos)
        return PainelDaAutomacao(
            ligada=politica.ligada,
            mudada_em=politica.mudada_em,
            entraram=tuple(entraram),
            lote=LoteAprovado(aprovado_em=_quando(do_lote[0]), nao_vistos=len(do_lote))
            if do_lote
            else None,
            conferencia=politica.conferencia,
            esperando_conferencia=sum(
                1
                for card in self._cards.listar_por_situacao(situacao=SituacaoDoCard.PROPOSTO)
                if card.aguarda_conferencia
            ),
        )

    def _conferencia_de(self, card: Card) -> ConferenciaDaEntrada | None:
        parecer = card.parecer
        if parecer is None:
            return None
        antes = None
        if parecer.veredito is Veredito.CORRIGIR:
            # A versão guardada por este parecer é a do mesmo instante.
            antes = next(
                (
                    versao.conteudo
                    for versao in self._cards.versoes_do_conceito(card.conceito_id)
                    if versao.card_id == card.id and versao.substituida_em == parecer.em
                ),
                None,
            )
        return ConferenciaDaEntrada(
            veredito=parecer.veredito,
            motivo=parecer.motivo,
            modelo=parecer.modelo,
            antes_frente=None if antes is None else antes.frente,
            antes_verso=None if antes is None else antes.verso,
        )


class AprovarTudoDaFila:
    """O Rafael aprova de uma vez o que estava na tela (ADR 0042, item 6). Não é a política."""

    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        comandos: ComandosDeConceitos,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._comandos = comandos
        self._relogio = relogio

    def executar(
        self, *, conceito_ids: Collection[ConceitoId], card_ids: Sequence[CardId]
    ) -> list[CardId]:
        """Só o que foi pedido: o que chegou depois de a tela carregar continua esperando.

        O que já foi decidido nesse meio-tempo é ignorado, e não derruba o resto.
        """
        proposto = SituacaoDoCard.PROPOSTO
        cards = [
            card
            for card in (self._cards.obter(card_id) for card_id in dict.fromkeys(card_ids))
            if card is not None and card.situacao is proposto and not card.arquivado
        ]
        resumos = self._conceitos.resumos(set(conceito_ids) | {card.conceito_id for card in cards})
        for conceito_id, resumo in resumos.items():
            if resumo.situacao is SituacaoDeAprovacao.PROPOSTO:
                self._comandos.aprovar(conceito_id)
        descartados = {
            conceito_id
            for conceito_id, resumo in resumos.items()
            if resumo.situacao is SituacaoDeAprovacao.DESCARTADO
        }

        aprovacao = Aprovacao(em=self._relogio.agora(), por=Aprovador.LOTE)
        aprovados = []
        for card in cards:
            if card.conceito_id in descartados:
                continue
            card.aprovar(aprovacao)
            self._cards.salvar(card)
            aprovados.append(card.id)
        return aprovados


class DesfazerLote:
    """Devolve à fila o que o último "aprovar tudo" pôs na revisão e ainda não foi visto."""

    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self) -> list[CardId]:
        lote = _ultimo_lote(self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO))
        for card in lote:
            card.devolver_a_fila()
            self._cards.salvar(card)
        return [card.id for card in lote]


def _ultimo_lote(ativos: Sequence[Card]) -> list[Card]:
    em_lote = [c for c in ativos if _entrou_por(c, Aprovador.LOTE) and c.agenda is None]
    if not em_lote:
        return []
    ultimo = max(_quando(card) for card in em_lote)
    return [card for card in em_lote if _quando(card) == ultimo]


def _entrou_por(card: Card, por: Aprovador, *, desde: datetime | None = None) -> bool:
    aprovacao = card.aprovacao
    if aprovacao is None or aprovacao.por is not por:
        return False
    return desde is None or aprovacao.em >= desde


def _quando(card: Card) -> datetime:
    assert card.aprovacao is not None, "só se pergunta de quem tem aprovação registrada"
    return card.aprovacao.em
