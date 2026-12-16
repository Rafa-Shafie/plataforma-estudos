"""As regras da dúvida (ADR 0053)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from estudos.pratica.dominio.duvida import (
    DeOnde,
    Duvida,
    DuvidaId,
    OrigemDaDuvida,
    mesma_pergunta,
)
from estudos.pratica.dominio.erros import DadoPessoalNaDuvida, DuvidaInvalida

AGORA = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)
DEPOIS = AGORA + timedelta(days=1)


def _duvida(pergunta: str = "Por que usar um heap?", detalhe: str | None = None) -> Duvida:
    return Duvida.registrar(
        id=DuvidaId(UUID(int=1)),
        pergunta=pergunta,
        origem=DeOnde(OrigemDaDuvida.PROJETO, detalhe),
        agora=AGORA,
    )


def test_nasce_aberta_sem_espacos_sobrando() -> None:
    duvida = _duvida("  Por que usar um heap?  ", "  ")

    assert duvida.pergunta == "Por que usar um heap?"
    assert duvida.origem.detalhe is None
    assert not duvida.resolvida
    assert not duvida.descartada


@pytest.mark.parametrize("pergunta", ["", "   ", "x" * 501])
def test_pergunta_vazia_ou_longa_demais_e_recusada(pergunta: str) -> None:
    with pytest.raises(DuvidaInvalida):
        _duvida(pergunta)


@pytest.mark.parametrize(
    "texto", ["Por que fulano@exemplo.com falha?", "Por que o 123456789 falha?"]
)
def test_dado_pessoal_e_recusado_em_qualquer_texto(texto: str) -> None:
    with pytest.raises(DadoPessoalNaDuvida):
        _duvida(texto)
    with pytest.raises(DadoPessoalNaDuvida):
        _duvida(detalhe=texto)
    with pytest.raises(DadoPessoalNaDuvida):
        _duvida().resolver(AGORA, texto)


def test_resolver_guarda_a_primeira_data_e_o_ultimo_texto() -> None:
    duvida = _duvida()

    duvida.resolver(AGORA)
    duvida.resolver(DEPOIS, "A raiz é sempre o menor.")
    duvida.resolver(DEPOIS)

    assert duvida.resolvida_em == AGORA
    assert duvida.entendimento == "A raiz é sempre o menor."


def test_reabrir_mantem_o_que_ele_tinha_entendido() -> None:
    duvida = _duvida()
    duvida.resolver(AGORA, "Achei que era isso.")

    duvida.reabrir()

    assert not duvida.resolvida
    assert duvida.entendimento == "Achei que era isso."


def test_descartar_de_novo_nao_muda_a_data_e_restaurar_volta() -> None:
    duvida = _duvida()
    duvida.descartar(AGORA)
    duvida.descartar(DEPOIS)

    assert duvida.descartada_em == AGORA

    duvida.restaurar()

    assert not duvida.descartada


@pytest.mark.parametrize(
    ("outra", "igual"),
    [
        ("por que USAR heaps", True),
        ("Por que usar o heap?", True),
        ("Por que usar uma fila?", False),
        ("Quando usar um heap em vez de uma lista?", False),
    ],
)
def test_so_as_mesmas_palavras_sao_a_mesma_pergunta(outra: str, igual: bool) -> None:
    assert mesma_pergunta("Por que usar um heap?", outra) is igual
