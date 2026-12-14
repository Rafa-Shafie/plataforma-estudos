"""As regras do Progresso (ADR 0049): acerto, faixa, primeira resposta do dia e recortes."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.avaliacao.dominio.progresso import (
    Aproveitamento,
    Faixa,
    Recorte,
    Resposta,
    Volume,
    ano_da_retrospectiva,
    inicio_do_recorte,
    primeiras_do_dia,
    volume,
)
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota

DIA = date(2026, 12, 16)  # uma quarta-feira
INSTANTE = datetime(2026, 12, 16, 15, 0, tzinfo=UTC)


def _resposta(
    posicao: int = 1,
    *,
    card: int = 1,
    nota: Nota = Nota.BOM,
    dia: date = DIA,
    era_nova: bool = False,
    minuto: int = 0,
) -> Resposta:
    return Resposta(
        posicao=posicao,
        card_id=CardId(UUID(int=card)),
        conceito_id=ConceitoId(UUID(int=100)),
        nota=nota,
        confianca=None,
        dia_de_estudo=dia,
        era_nova=era_nova,
        respondida_em=INSTANTE + timedelta(minutes=minuto),
    )


@pytest.mark.parametrize(
    ("nota", "acertou"),
    [(Nota.ERREI, False), (Nota.DIFICIL, True), (Nota.BOM, True), (Nota.FACIL, True)],
)
def test_acerto_e_dificil_bom_ou_facil(nota: Nota, acertou: bool) -> None:
    assert _resposta(nota=nota).acertou is acertou


@pytest.mark.parametrize(
    ("acertos", "respostas", "faixa", "percentual"),
    [
        (5, 5, Faixa.BEM, 100),
        (17, 20, Faixa.BEM, 85),
        (84, 100, Faixa.MAIS_OU_MENOS, 84),
        (3, 5, Faixa.MAIS_OU_MENOS, 60),
        (59, 100, Faixa.MAL, 59),
        (0, 5, Faixa.MAL, 0),
        (4, 4, Faixa.DADOS_INSUFICIENTES, 100),
        (0, 0, Faixa.DADOS_INSUFICIENTES, None),
    ],
)
def test_a_faixa_do_aproveitamento(
    acertos: int, respostas: int, faixa: Faixa, percentual: int | None
) -> None:
    medido = Aproveitamento(acertos=acertos, respostas=respostas)

    assert (medido.faixa, medido.percentual) == (faixa, percentual)


def test_so_a_primeira_resposta_de_cada_card_no_dia_conta() -> None:
    errou = _resposta(1, nota=Nota.ERREI, minuto=0)
    depois_acertou = _resposta(2, nota=Nota.BOM, minuto=10)
    outro_dia = _resposta(3, nota=Nota.BOM, dia=DIA + timedelta(days=1), minuto=1440)
    outro_card = _resposta(4, card=2, minuto=5)

    primeiras = primeiras_do_dia([depois_acertou, outro_dia, outro_card, errou])

    assert primeiras == [errou, outro_card, outro_dia]


def test_o_volume_conta_todas_as_respostas_e_os_cards_uma_vez() -> None:
    respostas = [
        _resposta(1, card=1, nota=Nota.ERREI, era_nova=True),
        _resposta(2, card=1),
        _resposta(3, card=2),
    ]

    assert volume(respostas) == Volume(respostas=3, cards=2, novos=1)
    assert volume([]) == Volume(respostas=0, cards=0, novos=0)


@pytest.mark.parametrize(
    ("recorte", "inicio"),
    [
        (Recorte.HOJE, date(2026, 12, 16)),
        (Recorte.SEMANA, date(2026, 12, 14)),
        (Recorte.MES, date(2026, 12, 1)),
        (Recorte.ANO, date(2026, 1, 1)),
        (Recorte.TUDO, None),
    ],
)
def test_onde_cada_recorte_comeca(recorte: Recorte, inicio: date | None) -> None:
    assert inicio_do_recorte(recorte, DIA) == inicio


@pytest.mark.parametrize(
    ("hoje", "ano"),
    [
        (date(2026, 12, 14), None),
        (date(2026, 12, 15), 2026),
        (date(2026, 12, 31), 2026),
        (date(2027, 1, 1), 2026),
        (date(2027, 1, 15), 2026),
        (date(2027, 1, 16), None),
        (date(2026, 7, 1), None),
    ],
)
def test_a_retrospectiva_abre_de_15_de_dezembro_a_15_de_janeiro(
    hoje: date, ano: int | None
) -> None:
    assert ano_da_retrospectiva(hoje) == ano
