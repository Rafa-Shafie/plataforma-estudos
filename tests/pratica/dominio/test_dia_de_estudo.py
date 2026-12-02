"""O dia de estudo vira às 03:00 (no fuso do Rafael), não à meia-noite."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from estudos.compartilhado.instante import InstanteSemFuso
from estudos.pratica.dominio.dia_de_estudo import dia_de_estudo, fim_do_dia_de_estudo

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
TRES_DA_MANHA = time(3, 0)


def _dia(instante: datetime) -> date:
    return dia_de_estudo(instante, fuso=SAO_PAULO, virada=TRES_DA_MANHA)


def test_as_02h59_ainda_e_o_dia_anterior() -> None:
    assert _dia(datetime(2026, 12, 3, 2, 59, tzinfo=SAO_PAULO)) == date(2026, 12, 2)


def test_as_03h00_ja_e_o_dia_novo() -> None:
    assert _dia(datetime(2026, 12, 3, 3, 0, tzinfo=SAO_PAULO)) == date(2026, 12, 3)


def test_meia_noite_ainda_e_o_dia_anterior() -> None:
    assert _dia(datetime(2026, 12, 3, 0, 0, tzinfo=SAO_PAULO)) == date(2026, 12, 2)


def test_o_fuso_do_rafael_manda_e_nao_o_do_instante() -> None:
    # 05:30 UTC é 02:30 em São Paulo (UTC-3): ainda é o dia anterior para o Rafael.
    assert _dia(datetime(2026, 12, 3, 5, 30, tzinfo=UTC)) == date(2026, 12, 2)
    # 06:00 UTC é 03:00 em São Paulo: dia novo.
    assert _dia(datetime(2026, 12, 3, 6, 0, tzinfo=UTC)) == date(2026, 12, 3)


def test_o_dia_de_estudo_termina_na_proxima_virada() -> None:
    fim = fim_do_dia_de_estudo(
        datetime(2026, 12, 2, 14, 0, tzinfo=SAO_PAULO), fuso=SAO_PAULO, virada=TRES_DA_MANHA
    )

    assert fim == datetime(2026, 12, 3, 3, 0, tzinfo=SAO_PAULO)


def test_de_madrugada_o_dia_de_estudo_termina_na_virada_de_hoje() -> None:
    fim = fim_do_dia_de_estudo(
        datetime(2026, 12, 3, 1, 0, tzinfo=SAO_PAULO), fuso=SAO_PAULO, virada=TRES_DA_MANHA
    )

    assert fim == datetime(2026, 12, 3, 3, 0, tzinfo=SAO_PAULO)


def test_instante_sem_fuso_e_recusado() -> None:
    with pytest.raises(InstanteSemFuso):
        _dia(datetime(2026, 12, 3, 12, 0))


FUSO_FIXO = timezone(timedelta(hours=-3))
INSTANTES = st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2100, 1, 1),
    timezones=st.just(UTC),
)
VIRADAS = st.times(min_value=time(0, 0), max_value=time(6, 0))


@given(INSTANTES, VIRADAS)
def test_um_dia_depois_o_dia_de_estudo_avanca_um_dia(instante: datetime, virada: time) -> None:
    hoje = dia_de_estudo(instante, fuso=FUSO_FIXO, virada=virada)
    amanha = dia_de_estudo(instante + timedelta(days=1), fuso=FUSO_FIXO, virada=virada)

    assert amanha == hoje + timedelta(days=1)


@given(INSTANTES, st.integers(min_value=0, max_value=100_000), VIRADAS)
def test_o_tempo_nunca_volta_o_dia(instante: datetime, segundos: int, virada: time) -> None:
    antes = dia_de_estudo(instante, fuso=FUSO_FIXO, virada=virada)
    depois = dia_de_estudo(instante + timedelta(seconds=segundos), fuso=FUSO_FIXO, virada=virada)

    assert depois >= antes


@given(INSTANTES, VIRADAS)
def test_o_fim_do_dia_fica_no_futuro_a_menos_de_24h_e_abre_o_dia_seguinte(
    instante: datetime, virada: time
) -> None:
    fim = fim_do_dia_de_estudo(instante, fuso=FUSO_FIXO, virada=virada)

    assert instante < fim <= instante + timedelta(days=1)
    assert dia_de_estudo(fim, fuso=FUSO_FIXO, virada=virada) == (
        dia_de_estudo(instante, fuso=FUSO_FIXO, virada=virada) + timedelta(days=1)
    )
    assert dia_de_estudo(fim - timedelta(microseconds=1), fuso=FUSO_FIXO, virada=virada) == (
        dia_de_estudo(instante, fuso=FUSO_FIXO, virada=virada)
    )


@given(INSTANTES, VIRADAS)
def test_na_hora_exata_da_virada_o_dia_muda(instante: datetime, virada: time) -> None:
    local = instante.astimezone(FUSO_FIXO)
    na_virada = datetime.combine(local.date(), virada, tzinfo=FUSO_FIXO)
    um_instante_antes = na_virada - timedelta(microseconds=1)

    antes = dia_de_estudo(um_instante_antes, fuso=FUSO_FIXO, virada=virada)
    depois = dia_de_estudo(na_virada, fuso=FUSO_FIXO, virada=virada)

    assert depois == antes + timedelta(days=1)
    assert depois == na_virada.date()
