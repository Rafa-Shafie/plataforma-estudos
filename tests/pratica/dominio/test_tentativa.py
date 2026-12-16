"""As regras da tentativa (ADR 0054)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro
from estudos.pratica.dominio.erros import DadoPessoalNaTentativa, TentativaInvalida
from estudos.pratica.dominio.tentativa import Questao, SituacaoDaTentativa, Tentativa

AGORA = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
DEPOIS = AGORA + timedelta(days=1)
DIA = date(2026, 12, 10)
CONCEITO = ConceitoId(UUID(int=9))


def _tentativa(*, acertou: bool = False, tipo: TipoDeErro | None = TipoDeErro.LACUNA) -> Tentativa:
    return Tentativa(
        id=TentativaId(UUID(int=1)),
        questao=Questao(Fonte.LISTA, "  Lista 2  ", 3, DIA),
        conceito_id=CONCEITO,
        acertou=acertou,
        tipo_de_erro=tipo,
        registrada_em=AGORA,
    )


def test_nasce_proposta_e_o_nome_sem_espacos_sobrando() -> None:
    tentativa = _tentativa()

    assert tentativa.situacao is SituacaoDaTentativa.PROPOSTA
    assert tentativa.questao.atividade == "Lista 2"


@pytest.mark.parametrize(
    ("atividade", "numero"), [("", 1), ("x" * 121, 1), ("Lista", 0), ("Lista", 1000)]
)
def test_questao_mal_identificada_e_recusada(atividade: str, numero: int) -> None:
    with pytest.raises(TentativaInvalida):
        Questao(Fonte.LISTA, atividade, numero, DIA)


def test_dado_pessoal_no_nome_e_recusado() -> None:
    with pytest.raises(DadoPessoalNaTentativa):
        Questao(Fonte.LISTA, "Lista de fulano@exemplo.com", 1, DIA)


def test_questao_certa_nao_tem_tipo_de_erro() -> None:
    with pytest.raises(TentativaInvalida):
        _tentativa(acertou=True, tipo=TipoDeErro.DESCUIDO)


def test_confirmar_publica_uma_vez_so() -> None:
    tentativa = _tentativa()

    evento = tentativa.confirmar(AGORA)

    assert evento is not None
    assert (evento.conceito_id, evento.acertou, evento.tipo_de_erro, evento.feita_em) == (
        CONCEITO,
        False,
        TipoDeErro.LACUNA,
        DIA,
    )
    assert tentativa.confirmar(DEPOIS) is None
    assert tentativa.confirmada_em == AGORA


def test_confirmada_nao_se_corrige() -> None:
    tentativa = _tentativa()
    tentativa.confirmar(AGORA)

    with pytest.raises(TentativaInvalida):
        tentativa.corrigir(conceito_id=CONCEITO, acertou=True, tipo_de_erro=None)


def test_so_a_confirmada_publica_ao_ser_descartada_e_restaurada_volta_a_proposta() -> None:
    proposta, confirmada = _tentativa(), _tentativa()
    confirmada.confirmar(AGORA)

    assert proposta.descartar(DEPOIS) is None
    assert confirmada.descartar(DEPOIS) is not None
    assert confirmada.descartar(DEPOIS) is None
    with pytest.raises(TentativaInvalida):
        confirmada.confirmar(DEPOIS)

    confirmada.restaurar()

    assert confirmada.situacao is SituacaoDaTentativa.PROPOSTA


@pytest.mark.parametrize(
    ("outra", "igual"),
    [
        (Questao(Fonte.LISTA, "LISTA   2", 3, DIA), True),
        (Questao(Fonte.LISTA, "Lista 2", 4, DIA), False),
        (Questao(Fonte.SIMULADO, "Lista 2", 3, DIA), False),
        (Questao(Fonte.LISTA, "Lista 2", 3, DIA + timedelta(days=1)), False),
    ],
)
def test_a_mesma_questao_no_mesmo_dia(outra: Questao, igual: bool) -> None:
    assert Questao(Fonte.LISTA, "Lista 2", 3, DIA).e_a_mesma(outra) is igual
