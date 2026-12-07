"""A API nunca escuta fora do próprio computador (ADR 0023): de fora, só pelo túnel."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "servir.py"


def _carregar() -> ModuleType:
    spec = importlib.util.spec_from_file_location("servir", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_o_servidor_sobe_so_em_127_0_0_1(monkeypatch: pytest.MonkeyPatch) -> None:
    servir = _carregar()
    chamadas: list[dict[str, Any]] = []
    monkeypatch.setattr(servir.uvicorn, "run", lambda *args, **kwargs: chamadas.append(kwargs))

    servir.main(["--porta", "9000"])

    assert chamadas == [{"factory": True, "host": "127.0.0.1", "port": 9000}]


def test_nao_existe_opcao_para_mudar_o_endereco() -> None:
    servir = _carregar()

    with pytest.raises(SystemExit):
        servir.main(["--host", "0.0.0.0"])
