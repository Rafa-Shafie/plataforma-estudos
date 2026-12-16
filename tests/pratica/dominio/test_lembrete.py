"""As regras do lembrete de revisão (ADR 0055)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime

import pytest

from estudos.pratica.dominio.erros import HoraDoLembreteInvalida, InscricaoInvalida
from estudos.pratica.dominio.lembrete import InscricaoDeAviso, Lembrete, aviso_de_revisao
from tests.pratica.contrato_do_lembrete import inscricao


def as_horas(hora: int, minuto: int = 0, *, dia: int = 2) -> datetime:
    return datetime(2026, 12, dia, hora, minuto)


def test_por_padrao_avisa_as_20h() -> None:
    assert not Lembrete().esta_na_hora(as_horas(19, 59))
    assert Lembrete().esta_na_hora(as_horas(20))


def test_se_o_notebook_ligar_atrasado_ainda_vale_no_mesmo_dia() -> None:
    assert Lembrete().esta_na_hora(as_horas(23, 30))
    assert not Lembrete().esta_na_hora(as_horas(0, 30, dia=3))


def test_uma_vez_por_dia() -> None:
    lembrete = Lembrete().olhado_em(date(2026, 12, 2))

    assert not lembrete.esta_na_hora(as_horas(21))
    assert lembrete.esta_na_hora(as_horas(20, dia=3))


@pytest.mark.parametrize("hora", [-1, 24])
def test_hora_fora_do_dia_e_recusada(hora: int) -> None:
    with pytest.raises(HoraDoLembreteInvalida):
        Lembrete().com_hora(hora)


def test_o_aviso_leva_so_a_quantidade() -> None:
    assert aviso_de_revisao(1).corpo == "1 card para revisar"
    assert aviso_de_revisao(8).corpo == "8 cards para revisar"


@pytest.mark.parametrize(
    "endereco",
    [
        "https://web.push.apple.com/abc",
        "https://fcm.googleapis.com/fcm/send/abc",
        "https://wns2-par02p.notify.windows.com/w/?token=abc",
    ],
)
def test_aceita_os_servicos_de_aviso_dos_navegadores(endereco: str) -> None:
    assert replace(inscricao(), endereco=endereco).endereco == endereco


@pytest.mark.parametrize(
    "endereco",
    [
        "http://web.push.apple.com/abc",
        "https://127.0.0.1/abc",
        "https://exemplo.com/abc",
        "https://web.push.apple.com.exemplo.com/abc",
        "https://web.push.apple.com:8443/abc",
        "https://alguem@web.push.apple.com/abc",
        "https://web.push.apple.com/a bc",
    ],
)
def test_o_servidor_nao_chama_um_endereco_qualquer(endereco: str) -> None:
    with pytest.raises(InscricaoInvalida):
        replace(inscricao(), endereco=endereco)


@pytest.mark.parametrize(("campo", "valor"), [("chave_publica", "abc"), ("segredo", "!!")])
def test_chaves_fora_do_formato_sao_recusadas(campo: str, valor: str) -> None:
    dados = {
        "endereco": inscricao().endereco,
        "chave_publica": inscricao().chave_publica,
        "segredo": inscricao().segredo,
        campo: valor,
    }
    with pytest.raises(InscricaoInvalida):
        InscricaoDeAviso(**dados)
