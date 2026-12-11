"""O card guardado no Arquivo (ADR 0045)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from uuid import UUID

import pytest

from estudos.pratica.contratos.card import RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.erros import CardNaoEstaAtivo, TransicaoDeCardInvalida
from tests.pratica.aplicacao.cenario import MEIO_DIA
from tests.pratica.contrato_repositorios import um_card, uma_agenda

AMANHA = MEIO_DIA + timedelta(days=1)
FIM_DO_DIA = MEIO_DIA + timedelta(hours=12)


def _respondido() -> Card:
    return um_card(1, agenda=uma_agenda(MEIO_DIA - timedelta(days=1), por_dia=True))


def test_guardado_nao_vence_nao_e_novo_e_continua_na_mesma_situacao() -> None:
    respondido, nunca_visto = _respondido(), um_card(2)

    respondido.arquivar(MEIO_DIA)
    nunca_visto.arquivar(MEIO_DIA)

    assert (respondido.arquivado, respondido.situacao) == (True, SituacaoDoCard.ATIVO)
    assert not respondido.esta_vencido(agora=MEIO_DIA, fim_do_dia_de_estudo=FIM_DO_DIA)
    assert not nunca_visto.e_novo
    assert nunca_visto.arquivado_em == MEIO_DIA


def test_arquivar_de_novo_nao_muda_a_data() -> None:
    card = um_card(1)

    card.arquivar(MEIO_DIA)
    card.arquivar(AMANHA)

    assert card.arquivado_em == MEIO_DIA


def test_de_volta_o_que_ja_foi_respondido_recomeca_como_novo() -> None:
    card = _respondido()
    card.arquivar(MEIO_DIA)

    card.trazer_de_volta()

    assert (card.arquivado, card.agenda, card.e_novo) == (False, None, True)


@pytest.mark.parametrize("situacao", [SituacaoDoCard.PROPOSTO, SituacaoDoCard.SUSPENSO])
def test_de_volta_cada_um_continua_sendo_o_que_era(situacao: SituacaoDoCard) -> None:
    card = um_card(1, situacao=situacao)
    card.arquivar(MEIO_DIA)

    card.trazer_de_volta()

    assert card.situacao is situacao


def test_so_volta_o_que_esta_no_arquivo_e_descartado_nao_entra() -> None:
    with pytest.raises(TransicaoDeCardInvalida, match="Arquivo"):
        um_card(1).trazer_de_volta()
    with pytest.raises(TransicaoDeCardInvalida, match="descartado"):
        um_card(2, situacao=SituacaoDoCard.DESCARTADO).arquivar(MEIO_DIA)


@pytest.mark.parametrize(
    ("situacao", "ato"),
    [
        (SituacaoDoCard.PROPOSTO, lambda c: c.aprovar()),
        (SituacaoDoCard.PROPOSTO, lambda c: c.segurar("motivo")),
        (SituacaoDoCard.PROPOSTO, lambda c: c.descartar()),
        (SituacaoDoCard.PROPOSTO, lambda c: c.editar(conteudo=c.conteudo)),
        (SituacaoDoCard.ATIVO, lambda c: c.suspender()),
        (SituacaoDoCard.ATIVO, lambda c: c.devolver_a_fila()),
        (SituacaoDoCard.SUSPENSO, lambda c: c.reativar()),
    ],
)
def test_guardado_nao_muda(situacao: SituacaoDoCard, ato: Callable[[Card], object]) -> None:
    card = um_card(1, situacao=situacao)
    card.arquivar(MEIO_DIA)

    with pytest.raises(TransicaoDeCardInvalida, match="Arquivo"):
        ato(card)


def test_guardado_nao_se_responde() -> None:
    card = um_card(1)
    card.arquivar(MEIO_DIA)

    with pytest.raises(CardNaoEstaAtivo, match="Arquivo"):
        card.responder(
            revisao_id=RevisaoId(UUID(int=9)),
            nota=Nota.BOM,
            nova_agenda=uma_agenda(AMANHA, por_dia=True),
            instante=MEIO_DIA,
            dia_de_estudo=MEIO_DIA.date(),
        )
