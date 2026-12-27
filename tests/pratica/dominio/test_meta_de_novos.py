"""Quantos cards novos a sessão traz, e que metas valem (ADR 0048 e ADR 0064)."""

from __future__ import annotations

import pytest

from estudos.pratica.dominio.erros import MetaDeNovosInvalida
from estudos.pratica.dominio.meta_de_novos import META_MAXIMA, quantos_novos, validar_meta


@pytest.mark.parametrize(
    ("meta", "hoje", "continuar", "esperado"),
    [(5, 0, False, 5), (5, 3, True, 2), (5, 5, False, 0), (5, 9, True, 1), (0, 0, False, 0)],
)
def test_ate_a_meta_os_que_faltam_e_depois_um_por_vez(
    meta: int, hoje: int, continuar: bool, esperado: int
) -> None:
    assert quantos_novos(meta=meta, iniciados_hoje=hoje, continuar=continuar) == esperado


def test_a_meta_vai_de_zero_ao_maximo() -> None:
    assert [validar_meta(m) for m in (0, META_MAXIMA)] == [0, META_MAXIMA]
    for fora in (-1, META_MAXIMA + 1):
        with pytest.raises(MetaDeNovosInvalida):
            validar_meta(fora)
