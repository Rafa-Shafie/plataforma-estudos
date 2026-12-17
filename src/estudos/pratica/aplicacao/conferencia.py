"""Casos de uso da conferência por um segundo modelo (ADR 0046).

`ListarParaConferir` diz o que o conferente precisa ver; `DarParecer` aplica o que ele disse.
Quem chama o modelo não é daqui: o núcleo só recebe o parecer pronto. Nenhuma ferramenta do
MCP chega a estes casos de uso.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ComandosDeConceitos,
    ConceitoId,
    ConsultaDeConceitos,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.erros import PedidoGrandeDemais
from estudos.pratica.aplicacao.portas import (
    FontesDosCards,
    RepositorioDaPolitica,
    RepositorioDeCards,
)
from estudos.pratica.aplicacao.propor_cards_sem_repetir import (
    MAXIMO_DE_CARDS_POR_PEDIDO,
    TAMANHO_MAXIMO_DA_FRENTE,
    TAMANHO_MAXIMO_DO_VERSO,
)
from estudos.pratica.contratos.card import CardId, OrigemDoCard, VersaoId
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.conferencia import Parecer, Veredito
from estudos.pratica.dominio.conteudo import ConteudoDoCard
from estudos.pratica.dominio.erros import ParecerInvalido
from estudos.pratica.dominio.politica_de_aprovacao import VERSAO_DA_POLITICA, motivos_para_segurar

MAXIMO_POR_CONFERENCIA = MAXIMO_DE_CARDS_POR_PEDIDO
TAMANHO_MAXIMO_DO_MOTIVO = 600


@dataclass(frozen=True)
class CardParaConferir:
    card_id: CardId
    conceito_id: ConceitoId
    conceito: str
    area: str | None
    nivel: NivelDoConceito | None
    frente: str
    verso: str
    origem: OrigemDoCard
    modelo_declarado: str | None
    outras_frentes: tuple[str, ...]
    """O que o conceito já tem na revisão: para o conferente perceber repetição de sentido."""
    texto_de_origem: str | None
    """O despejo de onde o card saiu, se saiu de um."""
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] = field(default_factory=dict)


class ResultadoDoParecer(StrEnum):
    APROVADO = "aprovado"
    CORRIGIDO = "corrigido"
    RETIDO = "retido"
    IGNORADO = "ignorado"
    """O card já não esperava: o Rafael decidiu antes, ou desligou a aprovação automática."""


class ListarParaConferir:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        politica: RepositorioDaPolitica,
        fontes: FontesDosCards,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._politica = politica
        self._fontes = fontes

    def executar(self) -> tuple[CardParaConferir, ...]:
        """Do mais antigo ao mais novo. Com a aprovação automática desligada, nada."""
        if not self._politica.obter().ligada:
            return ()
        esperando = [
            card
            for card in self._cards.listar_por_situacao(situacao=SituacaoDoCard.PROPOSTO)
            if card.aguarda_conferencia
        ][:MAXIMO_POR_CONFERENCIA]
        resumos = self._conceitos.resumos({card.conceito_id for card in esperando})
        textos = self._fontes.textos([card.id for card in esperando])
        para_conferir = []
        for card in esperando:
            resumo = resumos.get(card.conceito_id)
            if resumo is None or resumo.situacao is SituacaoDeAprovacao.DESCARTADO:
                continue
            para_conferir.append(
                CardParaConferir(
                    card_id=card.id,
                    conceito_id=card.conceito_id,
                    conceito=resumo.nome,
                    area=resumo.area,
                    nivel=resumo.nivel,
                    frente=card.conteudo.frente,
                    verso=card.conteudo.verso,
                    origem=card.origem,
                    modelo_declarado=card.modelo_declarado,
                    outras_frentes=tuple(_frentes_na_revisao(self._cards, card.conceito_id)),
                    texto_de_origem=textos.get(card.id),
                    tipo=card.tipo.value,
                    detalhes=card.conteudo.detalhes,
                )
            )
        return tuple(para_conferir)


class DarParecer:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        comandos: ComandosDeConceitos,
        politica: RepositorioDaPolitica,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._comandos = comandos
        self._politica = politica
        self._ids = ids
        self._relogio = relogio

    def executar(
        self,
        *,
        card_id: CardId,
        veredito: Veredito,
        motivo: str,
        modelo: str,
        frente: str | None = None,
        verso: str | None = None,
    ) -> ResultadoDoParecer:
        """`frente` e `verso` só valem para corrigir; o que vier vazio fica como estava."""
        self._cards.travar_propostas()
        card = self._cards.obter(card_id)
        if card is None or not self._ainda_espera(card):
            return ResultadoDoParecer.IGNORADO
        motivo = motivo.strip()[:TAMANHO_MAXIMO_DO_MOTIVO]
        conteudo = None
        if veredito is Veredito.CORRIGIR:
            conteudo = _corrigido(card.conteudo, frente=frente, verso=verso)
            if conteudo == card.conteudo:
                veredito, conteudo = Veredito.APROVAR, None
            else:
                # A correção passa pelas mesmas conferências de quem entra sozinho.
                repetida = self._motivos_da_correcao(card, conteudo)
                if repetida:
                    motivo = " ".join((motivo, *repetida))
                    veredito, conteudo = Veredito.RETER, None

        parecer = Parecer(veredito=veredito, motivo=motivo, modelo=modelo, em=self._relogio.agora())
        anterior = card.conferir(
            parecer,
            conteudo=conteudo,
            versao_id=VersaoId(self._ids.novo()),
            versao_da_politica=VERSAO_DA_POLITICA,
        )
        self._cards.salvar(card)
        if anterior is not None:
            self._cards.guardar_versao(anterior)
        if veredito is Veredito.RETER:
            return ResultadoDoParecer.RETIDO

        # O conceito novo entra junto com o primeiro card dele que entra.
        if self._conceitos.situacao_do(card.conceito_id) is SituacaoDeAprovacao.PROPOSTO:
            self._comandos.aprovar(card.conceito_id)
        if anterior is None:
            return ResultadoDoParecer.APROVADO
        return ResultadoDoParecer.CORRIGIDO

    def _ainda_espera(self, card: Card) -> bool:
        return (
            self._politica.obter().ligada
            and card.situacao is SituacaoDoCard.PROPOSTO
            and card.aguarda_conferencia
            and not card.arquivado
            and self._conceitos.situacao_do(card.conceito_id) is not SituacaoDeAprovacao.DESCARTADO
        )

    def _motivos_da_correcao(self, card: Card, conteudo: ConteudoDoCard) -> tuple[str, ...]:
        return motivos_para_segurar(
            frente=conteudo.frente,
            verso=conteudo.verso,
            outras_frentes=_frentes_na_revisao(self._cards, card.conceito_id),
            nome_parecido=None,
            duvidoso=False,
        )


def _frentes_na_revisao(cards: RepositorioDeCards, conceito_id: ConceitoId) -> list[str]:
    return [
        card.conteudo.frente
        for situacao in (SituacaoDoCard.ATIVO, SituacaoDoCard.SUSPENSO)
        for card in cards.listar_do_conceito(conceito_id=conceito_id, situacao=situacao)
    ]


def _corrigido(atual: ConteudoDoCard, *, frente: str | None, verso: str | None) -> ConteudoDoCard:
    nova_frente, novo_verso = (frente or "").strip(), (verso or "").strip()
    if not nova_frente and not novo_verso:
        raise ParecerInvalido("Corrigir pede a frente ou o verso novo.")
    if len(nova_frente) > TAMANHO_MAXIMO_DA_FRENTE or len(novo_verso) > TAMANHO_MAXIMO_DO_VERSO:
        raise PedidoGrandeDemais("A correção passa do tamanho de um card.")
    return atual.com_textos(frente=nova_frente or atual.frente, verso=novo_verso or atual.verso)
