"""A ordem do aquecimento e o motivo do aviso (ADR 0062)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, OrigemDoCard, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.aquecimento import (
    MotivoDeAtencao,
    escolher_para_aquecer,
    motivo_de_atencao,
)
from estudos.pratica.dominio.card import Card
from estudos.pratica.dominio.conteudo import PerguntaResposta
from estudos.pratica.dominio.revisao import Revisao

ONTEM = datetime(2026, 12, 22, 12, tzinfo=UTC)


def card(numero: int) -> Card:
    return Card.propor(
        id=CardId(UUID(int=numero)),
        conceito_id=ConceitoId(UUID(int=100)),
        conteudo=PerguntaResposta(frente=f"p{numero}", verso="r"),
        origem=OrigemDoCard.MANUAL,
        criado_em=ONTEM,
    )


def revisao(numero: int, nota: Nota, *, horas_atras: int = 0) -> Revisao:
    return Revisao(
        id=RevisaoId(UUID(int=numero)),
        card_id=CardId(UUID(int=numero)),
        conceito_id=ConceitoId(UUID(int=100)),
        nota=nota,
        revisada_em=ONTEM - timedelta(hours=horas_atras),
        dia_de_estudo=date(2026, 12, 22),
        era_nova=False,
    )


def test_primeiro_errei_ou_dificil_depois_os_respondidos_ha_mais_tempo() -> None:
    ultimas = [
        revisao(1, Nota.BOM, horas_atras=1),
        revisao(2, Nota.FACIL, horas_atras=9),
        revisao(3, Nota.DIFICIL),
        revisao(4, Nota.ERREI, horas_atras=2),
    ]

    escolhidos = escolher_para_aquecer(
        [card(n) for n in (1, 2, 3, 4)], {r.card_id: r for r in ultimas}, quantos=3
    )

    assert [c.id.int for c in escolhidos] == [4, 3, 2]


def test_sem_vaga_no_dia_nao_escolhe_nenhum() -> None:
    ultima = revisao(1, Nota.BOM)

    assert escolher_para_aquecer([card(1)], {ultima.card_id: ultima}, quantos=-1) == []


@pytest.mark.parametrize(
    ("nota", "tem_tentativa", "esperado"),
    [
        (None, False, MotivoDeAtencao.NAO_TESTADO),
        (None, True, None),
        (Nota.ERREI, False, MotivoDeAtencao.ERROU),
        (Nota.DIFICIL, False, None),
    ],
)
def test_o_motivo_do_aviso(
    nota: Nota | None, tem_tentativa: bool, esperado: MotivoDeAtencao | None
) -> None:
    ultima = None if nota is None else revisao(1, nota)

    assert motivo_de_atencao(ultima, tem_tentativa=tem_tentativa) is esperado
