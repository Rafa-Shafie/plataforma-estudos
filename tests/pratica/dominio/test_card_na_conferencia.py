"""O card enquanto espera a conferência, e o que cada parecer faz com ele (ADR 0046)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, OrigemDoCard, VersaoId
from estudos.pratica.dominio.card import Aprovador, Card, SituacaoDoCard
from estudos.pratica.dominio.conferencia import Parecer, Veredito
from estudos.pratica.dominio.conteudo import PerguntaResposta
from estudos.pratica.dominio.erros import ParecerInvalido, TransicaoDeCardInvalida

AGORA = datetime(2026, 12, 11, 15, 0, tzinfo=UTC)
VERSAO = VersaoId(UUID(int=9))


def _esperando() -> Card:
    card = Card.propor(
        id=CardId(UUID(int=1)),
        conceito_id=ConceitoId(UUID(int=2)),
        conteudo=PerguntaResposta(frente="Status de não encontrado?", verso="200"),
        origem=OrigemDoCard.DESPEJO,
        criado_em=AGORA,
    )
    card.aguardar_conferencia()
    return card


def _parecer(veredito: Veredito, motivo: str = "motivo") -> Parecer:
    return Parecer(veredito=veredito, motivo=motivo, modelo="claude-opus-5-5", em=AGORA)


def _conferir(card: Card, parecer: Parecer, conteudo: PerguntaResposta | None = None) -> object:
    return card.conferir(parecer, conteudo=conteudo, versao_id=VERSAO, versao_da_politica=1)


def test_quem_espera_a_conferencia_continua_proposto_e_fora_da_revisao() -> None:
    card = _esperando()

    assert card.aguarda_conferencia
    assert card.situacao is SituacaoDoCard.PROPOSTO
    assert not card.e_novo


def test_aprovado_na_conferencia_entra_com_o_rastro() -> None:
    card = _esperando()

    anterior = _conferir(card, _parecer(Veredito.APROVAR, motivo=""))

    assert anterior is None
    assert card.situacao is SituacaoDoCard.ATIVO
    assert not card.aguarda_conferencia
    assert card.aprovacao is not None
    assert (card.aprovacao.por, card.aprovacao.em) == (Aprovador.CONFERENCIA, AGORA)
    assert card.parecer is not None
    assert card.parecer.modelo == "claude-opus-5-5"


def test_corrigido_na_conferencia_guarda_o_que_dizia_antes() -> None:
    card = _esperando()
    certo = PerguntaResposta(frente="Status de não encontrado?", verso="404")

    anterior = card.conferir(
        _parecer(Veredito.CORRIGIR), conteudo=certo, versao_id=VERSAO, versao_da_politica=1
    )

    assert anterior is not None
    assert (anterior.conteudo.verso, anterior.substituida_em) == ("200", AGORA)
    assert card.conteudo.verso == "404"
    assert card.situacao is SituacaoDoCard.ATIVO


def test_retido_na_conferencia_fica_na_fila_com_o_motivo() -> None:
    card = _esperando()

    _conferir(card, _parecer(Veredito.RETER, motivo="Não sei se o curso usa 404 ou 410."))

    assert card.situacao is SituacaoDoCard.PROPOSTO
    assert not card.aguarda_conferencia
    assert card.retido_por == "Na conferência: Não sei se o curso usa 404 ou 410."


def test_corrigir_sem_o_texto_novo_nao_vale() -> None:
    with pytest.raises(ParecerInvalido):
        _conferir(_esperando(), _parecer(Veredito.CORRIGIR))


def test_parecer_pede_modelo_e_motivo() -> None:
    with pytest.raises(ParecerInvalido):
        Parecer(veredito=Veredito.APROVAR, motivo="", modelo=" ", em=AGORA)
    with pytest.raises(ParecerInvalido):
        _parecer(Veredito.RETER, motivo="  ")


def test_o_que_o_rafael_decide_encerra_a_espera() -> None:
    aprovado, descartado, editado = _esperando(), _esperando(), _esperando()

    aprovado.aprovar()
    descartado.descartar()
    editado.editar(conteudo=PerguntaResposta(frente="Outra?", verso="404"))

    assert not any(c.aguarda_conferencia for c in (aprovado, descartado, editado))
    with pytest.raises(TransicaoDeCardInvalida):
        _conferir(editado, _parecer(Veredito.APROVAR))
