"""Parâmetros de revisão: configuração validada."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

import pytest

from estudos.pratica.dominio.erros import ParametrosDeRevisaoInvalidos
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


def test_limite_negativo_e_recusado() -> None:
    with pytest.raises(ParametrosDeRevisaoInvalidos):
        ParametrosDeRevisao(limite_de_novos_por_dia=-1, fuso=UTC, virada_do_dia=time(3, 0))


def test_limite_zero_e_valido() -> None:
    parametros = ParametrosDeRevisao(limite_de_novos_por_dia=0, fuso=UTC, virada_do_dia=time(3, 0))

    assert parametros.limite_de_novos_por_dia == 0


def test_hora_de_virada_nao_leva_fuso_proprio() -> None:
    with pytest.raises(ParametrosDeRevisaoInvalidos):
        ParametrosDeRevisao(
            limite_de_novos_por_dia=10,
            fuso=UTC,
            virada_do_dia=time(3, 0, tzinfo=UTC),
        )


def test_calcula_o_dia_de_estudo_com_o_fuso_e_a_virada_configurados() -> None:
    parametros = ParametrosDeRevisao(limite_de_novos_por_dia=10, fuso=UTC, virada_do_dia=time(4, 0))

    assert parametros.dia_de_estudo(datetime(2026, 12, 3, 3, 59, tzinfo=UTC)) == date(2026, 12, 2)
    assert parametros.dia_de_estudo(datetime(2026, 12, 3, 4, 0, tzinfo=UTC)) == date(2026, 12, 3)
