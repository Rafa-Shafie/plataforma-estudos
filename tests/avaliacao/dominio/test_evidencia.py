"""Nível de evidência e dificuldade recente (ADR 0062)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.avaliacao.dominio.evidencia import (
    Dificuldade,
    NivelDeEvidencia,
    dificuldade,
    evidencia,
)
from estudos.avaliacao.dominio.padroes import Resultado
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.contratos.tentativa import Fonte, TentativaId

HOJE = date(2026, 12, 23)
AVL, OUTRO = ConceitoId(UUID(int=1)), ConceitoId(UUID(int=2))


def resposta(nota: Nota = Nota.BOM, *, atras: int = 0, conceito: ConceitoId = AVL) -> Resposta:
    return Resposta(
        posicao=1,
        card_id=CardId(UUID(int=9)),
        conceito_id=conceito,
        nota=nota,
        confianca=None,
        dia_de_estudo=HOJE - timedelta(days=atras),
        era_nova=False,
        respondida_em=datetime(2026, 12, 23, 12, tzinfo=UTC),
    )


def tentativa(*, atras: int = 0) -> Resultado:
    return Resultado(
        posicao=1,
        tentativa_id=TentativaId(UUID(int=7)),
        conceito_id=AVL,
        fonte=Fonte.LISTA,
        acertou=True,
        tipo_de_erro=None,
        confianca=None,
        feita_em=HOJE - timedelta(days=atras),
    )


@pytest.mark.parametrize(
    ("atras", "esperado"),
    [
        ([], NivelDeEvidencia.NAO_TESTADO),
        ([0], NivelDeEvidencia.POUCA),
        ([0, 0, 0, 0, 0, 0], NivelDeEvidencia.POUCA),  # um dia só
        ([0, 0, 0, 1], NivelDeEvidencia.POUCA),  # quatro respostas
        ([0, 0, 0, 0, 1], NivelDeEvidencia.FIRME),
    ],
)
def test_o_nivel_pede_cinco_respostas_em_dois_dias(
    atras: list[int], esperado: NivelDeEvidencia
) -> None:
    assert evidencia(AVL, [resposta(atras=a) for a in atras], []).nivel is esperado


def test_tentativa_confirmada_soma_e_outro_conceito_nao() -> None:
    respostas = [resposta(), resposta(), resposta(conceito=OUTRO)]

    medida = evidencia(AVL, respostas, [tentativa(), tentativa(), tentativa(atras=3)])

    assert (medida.respostas, medida.dias, medida.nivel) == (5, 2, NivelDeEvidencia.FIRME)


def test_dificuldade_conta_errei_e_dificil_dos_ultimos_trinta_dias() -> None:
    respostas = [
        resposta(Nota.ERREI, atras=29),
        resposta(Nota.ERREI, atras=30),  # fora da janela
        resposta(Nota.DIFICIL),
        resposta(Nota.BOM),
        resposta(Nota.ERREI, conceito=OUTRO),
    ]

    assert dificuldade(AVL, respostas, HOJE) == Dificuldade(errei=1, dificil=1)
