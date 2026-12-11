"""Repositório de cards no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.saida.modelos import CardRegistro, CardVersaoRegistro
from estudos.pratica.contratos.card import CardId, OrigemDoCard, VersaoId
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import (
    Aprovacao,
    Aprovador,
    Card,
    SituacaoDoCard,
    VersaoAnterior,
)
from estudos.pratica.dominio.conferencia import Parecer, Veredito
from estudos.pratica.dominio.conteudo import ConteudoDoCard, PerguntaResposta, TipoDeCard


class TipoDeCardDesconhecido(ErroDeAplicacao):
    """O banco tem um card de um tipo que este código ainda não sabe montar."""


class DadosDeCardInconsistentes(ErroDeAplicacao):
    """A linha do card contradiz a regra de agenda completa (a tabela já a protege)."""


# Número do cadeado do Postgres que protege a proposta de cards (ADR 0042).
_CADEADO_DE_CARDS = 7_242_002


class RepositorioDeCardsPostgres:
    """Cumpre a porta `RepositorioDeCards`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self, card_id: CardId) -> Card | None:
        registro = self._sessao.get(CardRegistro, card_id)
        return None if registro is None else _para_dominio(registro)

    def salvar(self, card: Card) -> None:
        self._sessao.merge(_para_registro(card))
        self._sessao.flush()

    def listar_vencidos(self, *, agora: datetime, fim_do_dia_de_estudo: datetime) -> Sequence[Card]:
        """Por dia vence se cair antes do fim do dia de estudo; por hora, se cair até agora."""
        consulta = (
            select(CardRegistro)
            .where(
                CardRegistro.situacao == SituacaoDoCard.ATIVO.value,
                CardRegistro.arquivado_em.is_(None),
                CardRegistro.agenda_vence_em.is_not(None),
                or_(
                    and_(
                        CardRegistro.agenda_por_dia.is_(True),
                        CardRegistro.agenda_vence_em < fim_do_dia_de_estudo,
                    ),
                    and_(
                        CardRegistro.agenda_por_dia.is_(False),
                        CardRegistro.agenda_vence_em <= agora,
                    ),
                ),
            )
            .order_by(CardRegistro.agenda_vence_em, CardRegistro.id)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def vencimentos_aguardando(
        self, *, agora: datetime, fim_do_dia_de_estudo: datetime
    ) -> Sequence[datetime]:
        consulta = (
            select(CardRegistro.agenda_vence_em)
            .where(
                CardRegistro.situacao == SituacaoDoCard.ATIVO.value,
                CardRegistro.arquivado_em.is_(None),
                CardRegistro.agenda_por_dia.is_(False),
                CardRegistro.agenda_vence_em > agora,
                CardRegistro.agenda_vence_em < fim_do_dia_de_estudo,
            )
            .order_by(CardRegistro.agenda_vence_em)
        )
        return [vence_em for vence_em in self._sessao.scalars(consulta) if vence_em is not None]

    def listar_novos(self, *, limite: int) -> Sequence[Card]:
        consulta = (
            select(CardRegistro)
            .where(
                CardRegistro.situacao == SituacaoDoCard.ATIVO.value,
                CardRegistro.arquivado_em.is_(None),
                CardRegistro.agenda_vence_em.is_(None),
            )
            .order_by(CardRegistro.criado_em, CardRegistro.id)
            .limit(limite)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def listar_por_situacao(self, *, situacao: SituacaoDoCard) -> Sequence[Card]:
        consulta = (
            select(CardRegistro)
            .where(
                CardRegistro.situacao == situacao.value,
                CardRegistro.arquivado_em.is_(None),
            )
            .order_by(CardRegistro.criado_em, CardRegistro.id)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def listar_do_conceito(
        self, *, conceito_id: ConceitoId, situacao: SituacaoDoCard
    ) -> Sequence[Card]:
        consulta = (
            select(CardRegistro)
            .where(
                CardRegistro.conceito_id == conceito_id,
                CardRegistro.situacao == situacao.value,
            )
            .order_by(CardRegistro.criado_em, CardRegistro.id)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def listar_arquivados(self) -> Sequence[Card]:
        consulta = (
            select(CardRegistro)
            .where(CardRegistro.arquivado_em.is_not(None))
            .order_by(CardRegistro.criado_em, CardRegistro.id)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def travar_propostas(self) -> None:
        # Solto sozinho no fim da transação. Quem espera relê o que o outro gravou.
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DE_CARDS)))

    def guardar_versao(self, versao: VersaoAnterior) -> None:
        self._sessao.add(
            CardVersaoRegistro(
                id=versao.id,
                card_id=versao.card_id,
                tipo=versao.conteudo.tipo.value,
                conteudo=_conteudo_para_json(versao.conteudo),
                substituida_em=versao.substituida_em,
            )
        )
        self._sessao.flush()

    def versoes_do_conceito(self, conceito_id: ConceitoId) -> Sequence[VersaoAnterior]:
        consulta = (
            select(CardVersaoRegistro)
            .join(CardRegistro, CardRegistro.id == CardVersaoRegistro.card_id)
            .where(CardRegistro.conceito_id == conceito_id)
            .order_by(CardVersaoRegistro.substituida_em, CardVersaoRegistro.id)
        )
        return [_versao_do_registro(registro) for registro in self._sessao.scalars(consulta)]


def _versao_do_registro(registro: CardVersaoRegistro) -> VersaoAnterior:
    return VersaoAnterior(
        id=VersaoId(registro.id),
        card_id=CardId(registro.card_id),
        conteudo=_conteudo_do_registro(registro.tipo, registro.conteudo),
        substituida_em=registro.substituida_em,
    )


def _para_registro(card: Card) -> CardRegistro:
    agenda = card.agenda
    aprovacao = card.aprovacao
    parecer = card.parecer
    return CardRegistro(
        id=card.id,
        conceito_id=card.conceito_id,
        tipo=card.tipo.value,
        conteudo=_conteudo_para_json(card.conteudo),
        origem=card.origem.value,
        situacao=card.situacao.value,
        criado_em=card.criado_em,
        agenda_vence_em=None if agenda is None else agenda.vence_em,
        agenda_por_dia=None if agenda is None else agenda.por_dia,
        agenda_dados=None if agenda is None else agenda.dados_do_algoritmo,
        aprovado_em=None if aprovacao is None else aprovacao.em,
        aprovado_por=None if aprovacao is None else aprovacao.por.value,
        versao_da_politica=None if aprovacao is None else aprovacao.versao_da_politica,
        retido_por=card.retido_por,
        arquivado_em=card.arquivado_em,
        aguarda_conferencia=card.aguarda_conferencia,
        parecer_veredito=None if parecer is None else parecer.veredito.value,
        parecer_motivo=None if parecer is None else parecer.motivo,
        parecer_modelo=None if parecer is None else parecer.modelo,
        parecer_em=None if parecer is None else parecer.em,
        modelo_declarado=card.modelo_declarado,
    )


def _para_dominio(registro: CardRegistro) -> Card:
    return Card(
        id=CardId(registro.id),
        conceito_id=ConceitoId(registro.conceito_id),
        conteudo=_conteudo_do_registro(registro.tipo, registro.conteudo),
        origem=OrigemDoCard(registro.origem),
        situacao=SituacaoDoCard(registro.situacao),
        agenda=_agenda_do_registro(registro),
        criado_em=registro.criado_em,
        aprovacao=_aprovacao_do_registro(registro),
        retido_por=registro.retido_por,
        arquivado_em=registro.arquivado_em,
        aguarda_conferencia=registro.aguarda_conferencia,
        parecer=_parecer_do_registro(registro),
        modelo_declarado=registro.modelo_declarado,
    )


def _parecer_do_registro(registro: CardRegistro) -> Parecer | None:
    if (
        registro.parecer_em is None
        or registro.parecer_veredito is None
        or registro.parecer_motivo is None
        or registro.parecer_modelo is None
    ):
        return None
    return Parecer(
        veredito=Veredito(registro.parecer_veredito),
        motivo=registro.parecer_motivo,
        modelo=registro.parecer_modelo,
        em=registro.parecer_em,
    )


def _aprovacao_do_registro(registro: CardRegistro) -> Aprovacao | None:
    if registro.aprovado_em is None or registro.aprovado_por is None:
        return None
    return Aprovacao(
        em=registro.aprovado_em,
        por=Aprovador(registro.aprovado_por),
        versao_da_politica=registro.versao_da_politica,
    )


def _agenda_do_registro(registro: CardRegistro) -> EstadoDeAgenda | None:
    if registro.agenda_vence_em is None:
        return None
    if registro.agenda_por_dia is None or registro.agenda_dados is None:
        raise DadosDeCardInconsistentes(f"A agenda do card {registro.id} está incompleta.")
    return EstadoDeAgenda(
        vence_em=registro.agenda_vence_em,
        por_dia=registro.agenda_por_dia,
        dados_do_algoritmo=registro.agenda_dados,
    )


def _conteudo_para_json(conteudo: ConteudoDoCard) -> dict[str, Any]:
    return {"frente": conteudo.frente, "verso": conteudo.verso}


def _conteudo_do_registro(tipo: str, dados: dict[str, Any]) -> ConteudoDoCard:
    # Um tipo novo de card ganha o seu ramo aqui, junto com a sua classe de conteúdo.
    if tipo == TipoDeCard.PERGUNTA_RESPOSTA.value:
        return PerguntaResposta(frente=dados["frente"], verso=dados["verso"])
    raise TipoDeCardDesconhecido(f"Tipo de card desconhecido: '{tipo}'.")
