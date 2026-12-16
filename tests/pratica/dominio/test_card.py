"""Regras do agregado Card."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.compartilhado.instante import InstanteSemFuso
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, OrigemDoCard, RevisaoId, VersaoId
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.conteudo import PerguntaResposta, TipoDeCard
from estudos.pratica.dominio.erros import (
    CardNaoEstaAtivo,
    ConteudoDeCardInvalido,
    TransicaoDeCardInvalida,
)

AGORA = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
DIA = date(2026, 12, 2)


def _card_proposto() -> Card:
    return Card.propor(
        id=CardId(UUID(int=1)),
        conceito_id=ConceitoId(UUID(int=2)),
        conteudo=PerguntaResposta(
            frente="O que é um heap?", verso="Árvore com a propriedade de heap."
        ),
        origem=OrigemDoCard.DESPEJO,
        criado_em=AGORA,
    )


def _card_ativo() -> Card:
    card = _card_proposto()
    card.aprovar()
    return card


def _agenda(*, dias: int = 1, por_dia: bool = True) -> EstadoDeAgenda:
    return EstadoDeAgenda(
        vence_em=AGORA + timedelta(days=dias), por_dia=por_dia, dados_do_algoritmo="v1"
    )


def _vencido(card: Card, *, agora: datetime, fim_do_dia: datetime) -> bool:
    return card.esta_vencido(agora=agora, fim_do_dia_de_estudo=fim_do_dia)


def _responder(card: Card, nota: Nota = Nota.BOM, *, id_da_revisao: int = 10) -> None:
    card.responder(
        revisao_id=RevisaoId(UUID(int=id_da_revisao)),
        nota=nota,
        nova_agenda=_agenda(),
        instante=AGORA,
        dia_de_estudo=DIA,
    )


def test_card_nasce_proposto_e_sem_agenda() -> None:
    card = _card_proposto()

    assert card.situacao is SituacaoDoCard.PROPOSTO
    assert card.agenda is None
    assert card.tipo is TipoDeCard.PERGUNTA_RESPOSTA
    assert card.origem is OrigemDoCard.DESPEJO


def test_card_proposto_nao_e_novo_nem_vencido() -> None:
    card = _card_proposto()

    assert not card.e_novo
    depois = AGORA + timedelta(days=365)
    assert not _vencido(card, agora=depois, fim_do_dia=depois)


@pytest.mark.parametrize(("frente", "verso"), [("", "r"), ("   ", "r"), ("p", ""), ("p", " \n")])
def test_frente_e_verso_nao_podem_ser_vazios(frente: str, verso: str) -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        PerguntaResposta(frente=frente, verso=verso)


def test_instante_de_criacao_precisa_de_fuso() -> None:
    with pytest.raises(InstanteSemFuso):
        Card.propor(
            id=CardId(UUID(int=1)),
            conceito_id=ConceitoId(UUID(int=2)),
            conteudo=PerguntaResposta(frente="p", verso="r"),
            origem=OrigemDoCard.MANUAL,
            criado_em=datetime(2026, 12, 2, 12, 0),
        )


def test_aprovar_deixa_o_card_ativo_e_novo() -> None:
    card = _card_proposto()

    card.aprovar()

    assert card.situacao is SituacaoDoCard.ATIVO
    assert card.e_novo


def test_descartar_proposto() -> None:
    card = _card_proposto()

    card.descartar()

    assert card.situacao is SituacaoDoCard.DESCARTADO
    assert not card.e_novo


def test_card_ativo_nao_pode_ser_descartado_nem_aprovado_de_novo() -> None:
    card = _card_ativo()

    with pytest.raises(TransicaoDeCardInvalida):
        card.descartar()
    with pytest.raises(TransicaoDeCardInvalida):
        card.aprovar()


def test_card_descartado_nao_volta() -> None:
    card = _card_proposto()
    card.descartar()

    with pytest.raises(TransicaoDeCardInvalida):
        card.aprovar()


def test_card_proposto_pode_ser_editado() -> None:
    card = _card_proposto()
    novo = PerguntaResposta(frente="O que é um min-heap?", verso="O menor fica na raiz.")

    card.editar(conteudo=novo)

    assert card.conteudo == novo
    assert card.situacao is SituacaoDoCard.PROPOSTO


@pytest.mark.parametrize("decidir", [Card.aprovar, Card.descartar])
def test_card_decidido_nao_pode_ser_editado(decidir: Callable[[Card], None]) -> None:
    card = _card_proposto()
    original = card.conteudo
    decidir(card)

    with pytest.raises(TransicaoDeCardInvalida):
        card.editar(conteudo=PerguntaResposta(frente="outra", verso="coisa"))

    assert card.conteudo == original


def test_card_proposto_nao_pode_ser_respondido() -> None:
    card = _card_proposto()

    with pytest.raises(CardNaoEstaAtivo):
        _responder(card)

    assert card.agenda is None
    assert card.retirar_eventos() == ()


def test_card_descartado_nao_pode_ser_respondido() -> None:
    card = _card_proposto()
    card.descartar()

    with pytest.raises(CardNaoEstaAtivo):
        _responder(card)

    assert card.agenda is None
    assert card.retirar_eventos() == ()


def test_responder_atualiza_a_agenda_e_devolve_a_revisao() -> None:
    card = _card_ativo()

    revisao = card.responder(
        revisao_id=RevisaoId(UUID(int=10)),
        nota=Nota.DIFICIL,
        nova_agenda=_agenda(dias=2),
        instante=AGORA,
        dia_de_estudo=DIA,
    )

    assert card.agenda == _agenda(dias=2)
    assert revisao.card_id == card.id
    assert revisao.conceito_id == card.conceito_id
    assert revisao.nota is Nota.DIFICIL
    assert revisao.revisada_em == AGORA
    assert revisao.dia_de_estudo == DIA


def test_primeira_resposta_e_nova_e_as_seguintes_nao() -> None:
    card = _card_ativo()

    primeira = card.responder(
        revisao_id=RevisaoId(UUID(int=10)),
        nota=Nota.BOM,
        nova_agenda=_agenda(),
        instante=AGORA,
        dia_de_estudo=DIA,
    )
    segunda = card.responder(
        revisao_id=RevisaoId(UUID(int=11)),
        nota=Nota.BOM,
        nova_agenda=_agenda(dias=3),
        instante=AGORA,
        dia_de_estudo=DIA,
    )

    assert primeira.era_nova
    assert not segunda.era_nova
    assert not card.e_novo


def test_responder_registra_o_evento_revisao_registrada() -> None:
    card = _card_ativo()

    _responder(card, Nota.ERREI)
    eventos = card.retirar_eventos()

    assert eventos == (
        RevisaoRegistrada(
            ocorreu_em=AGORA,
            card_id=card.id,
            conceito_id=card.conceito_id,
            nota=Nota.ERREI,
            dia_de_estudo=DIA,
            era_nova=True,
            confianca=None,
            revisao_id=RevisaoId(UUID(int=10)),
        ),
    )


def test_retirar_eventos_zera_a_lista() -> None:
    card = _card_ativo()
    _responder(card)

    assert len(card.retirar_eventos()) == 1
    assert card.retirar_eventos() == ()


def _card_respondido(*, por_dia: bool) -> Card:
    card = _card_ativo()
    card.responder(
        revisao_id=RevisaoId(UUID(int=10)),
        nota=Nota.BOM,
        nova_agenda=_agenda(dias=1, por_dia=por_dia),
        instante=AGORA,
        dia_de_estudo=DIA,
    )
    return card


def test_agenda_por_hora_vence_na_hora_exata() -> None:
    card = _card_respondido(por_dia=False)
    vence_em = AGORA + timedelta(days=1)
    fim_do_dia_distante = vence_em + timedelta(days=30)  # o fim do dia não importa aqui

    assert not _vencido(card, agora=vence_em - timedelta(seconds=1), fim_do_dia=fim_do_dia_distante)
    assert _vencido(card, agora=vence_em, fim_do_dia=fim_do_dia_distante)
    assert _vencido(card, agora=vence_em + timedelta(days=30), fim_do_dia=fim_do_dia_distante)


def test_agenda_por_dia_vence_desde_a_virada_do_dia_em_que_cai() -> None:
    """Como no Anki: o card que vence hoje às 18h já aparece de manhã (ADR 0020)."""
    card = _card_respondido(por_dia=True)  # vence em 3 dez, 12:00 UTC
    inicio_do_dia = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)  # começo do dia de estudo
    fim_do_dia = datetime(2026, 12, 4, 6, 0, tzinfo=UTC)
    dia_anterior = datetime(2026, 12, 3, 5, 59, tzinfo=UTC)
    fim_do_dia_anterior = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)

    assert _vencido(card, agora=inicio_do_dia, fim_do_dia=fim_do_dia)
    assert not _vencido(card, agora=dia_anterior, fim_do_dia=fim_do_dia_anterior)


def test_agenda_por_dia_vencida_ha_dias_continua_vencida() -> None:
    card = _card_respondido(por_dia=True)
    agora = AGORA + timedelta(days=40)

    assert _vencido(card, agora=agora, fim_do_dia=agora + timedelta(hours=10))


def test_agenda_sem_fuso_e_recusada() -> None:
    with pytest.raises(InstanteSemFuso):
        EstadoDeAgenda(vence_em=datetime(2026, 12, 3, 12, 0), por_dia=True, dados_do_algoritmo="v1")


def test_vencimento_exige_instantes_com_fuso() -> None:
    card = _card_respondido(por_dia=True)

    with pytest.raises(InstanteSemFuso):
        card.esta_vencido(agora=datetime(2026, 12, 3, 12, 0), fim_do_dia_de_estudo=AGORA)


def _aguardando(card: Card, *, agora: datetime, fim_do_dia: datetime) -> bool:
    return card.esta_aguardando(agora=agora, fim_do_dia_de_estudo=fim_do_dia)


def test_card_errado_aguarda_ate_vencer_mais_tarde_no_mesmo_dia() -> None:
    """O card por hora que vence daqui a pouco, ainda hoje, aguarda (ADR 0024)."""
    card = _card_respondido(por_dia=False)  # vence em 3 dez, 12:00 UTC
    vence_em = AGORA + timedelta(days=1)
    fim_do_dia = vence_em + timedelta(hours=6)

    assert _aguardando(card, agora=vence_em - timedelta(minutes=10), fim_do_dia=fim_do_dia)
    assert not _aguardando(card, agora=vence_em, fim_do_dia=fim_do_dia)  # já venceu
    assert _vencido(card, agora=vence_em, fim_do_dia=fim_do_dia)


def test_card_que_so_vence_amanha_nao_aguarda() -> None:
    card = _card_respondido(por_dia=False)
    vence_em = AGORA + timedelta(days=1)

    assert not _aguardando(card, agora=vence_em - timedelta(hours=1), fim_do_dia=vence_em)


def test_agenda_por_dia_nunca_aguarda() -> None:
    card = _card_respondido(por_dia=True)
    vence_em = AGORA + timedelta(days=1)

    assert not _aguardando(
        card, agora=vence_em - timedelta(hours=1), fim_do_dia=vence_em + timedelta(hours=6)
    )


def test_card_novo_ou_proposto_nao_aguarda() -> None:
    fim_do_dia = AGORA + timedelta(hours=6)

    assert not _aguardando(_card_ativo(), agora=AGORA, fim_do_dia=fim_do_dia)
    assert not _aguardando(_card_proposto(), agora=AGORA, fim_do_dia=fim_do_dia)


# --- o que ja foi aprovado (ADR 0031) ---

OUTRO_CONTEUDO = PerguntaResposta(frente="O que e um min-heap?", verso="O menor fica na raiz.")


def _card_com_agenda() -> Card:
    card = _card_ativo()
    _responder(card)
    return card


def test_suspender_tira_da_revisao_sem_perder_a_agenda() -> None:
    card = _card_com_agenda()
    agenda = card.agenda

    card.suspender()

    assert card.situacao is SituacaoDoCard.SUSPENSO
    assert card.agenda == agenda
    assert not _vencido(card, agora=AGORA + timedelta(days=30), fim_do_dia=AGORA)
    with pytest.raises(CardNaoEstaAtivo):
        _responder(card, id_da_revisao=11)


def test_reativar_devolve_o_card_como_estava() -> None:
    card = _card_com_agenda()
    agenda = card.agenda
    card.suspender()

    card.reativar()

    assert card.situacao is SituacaoDoCard.ATIVO
    assert card.agenda == agenda


@pytest.mark.parametrize("fazer", [Card.suspender, Card.reativar])
def test_proposto_nao_se_suspende_nem_se_reativa(fazer: Callable[[Card], None]) -> None:
    with pytest.raises(TransicaoDeCardInvalida):
        fazer(_card_proposto())


def _corrigir(card: Card, *, tratar_como_novo: bool = False) -> PerguntaResposta:
    anterior = card.corrigir(
        conteudo=OUTRO_CONTEUDO,
        tratar_como_novo=tratar_como_novo,
        versao_id=VersaoId(UUID(int=50)),
        instante=AGORA,
    )
    assert (anterior.card_id, anterior.substituida_em) == (card.id, AGORA)
    assert isinstance(anterior.conteudo, PerguntaResposta)
    return anterior.conteudo


def test_corrigir_mantem_a_agenda_e_devolve_o_que_dizia_antes() -> None:
    card = _card_com_agenda()
    antes, agenda = card.conteudo, card.agenda

    assert _corrigir(card) == antes
    assert card.conteudo == OUTRO_CONTEUDO
    assert card.agenda == agenda


def test_corrigir_tratando_como_novo_zera_a_agenda() -> None:
    card = _card_com_agenda()

    _corrigir(card, tratar_como_novo=True)

    assert card.agenda is None
    assert card.e_novo


def test_suspenso_pode_ser_corrigido_e_continua_suspenso() -> None:
    card = _card_ativo()
    card.suspender()

    _corrigir(card)

    assert card.situacao is SituacaoDoCard.SUSPENSO


def test_proposto_nao_se_corrige() -> None:
    with pytest.raises(TransicaoDeCardInvalida):
        _corrigir(_card_proposto())
