"""O corte automático de gasto (ADR 0065, item 16)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

RAIZ = Path(__file__).resolve().parents[2]


def _carregar() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "decisao", RAIZ / "nuvem" / "corte" / "decisao.py"
    )
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.mark.parametrize(
    ("aviso", "corta"),
    [
        ({"costAmount": 0.05, "budgetAmount": 5.0}, False),
        ({"costAmount": 4.99, "budgetAmount": 5.0}, False),
        ({"costAmount": 5.0, "budgetAmount": 5.0}, True),
        ({"costAmount": 70, "budgetAmount": 5}, True),
    ],
)
def test_corta_quando_o_gasto_chega_ao_orcamento(aviso: dict[str, object], corta: bool) -> None:
    desligados: list[int] = []

    _carregar().tratar(aviso, desligar=lambda: desligados.append(1), simulado=False)

    assert bool(desligados) is corta


@pytest.mark.parametrize(
    "aviso",
    [
        {},
        {"costAmount": 9},
        {"costAmount": "9", "budgetAmount": 5},
        {"costAmount": 9, "budgetAmount": 0},
    ],
)
def test_aviso_que_nao_se_entende_e_erro_e_nao_corta(aviso: dict[str, object]) -> None:
    desligados: list[int] = []

    with pytest.raises(ValueError, match="orçamento"):
        _carregar().tratar(aviso, desligar=lambda: desligados.append(1), simulado=False)

    assert desligados == []


def test_no_ensaio_nada_e_desligado() -> None:
    desligados: list[int] = []

    resultado = _carregar().tratar(
        {"costAmount": 9, "budgetAmount": 5},
        desligar=lambda: desligados.append(1),
        simulado=True,
    )

    assert (resultado, desligados) == ("cortaria", [])
