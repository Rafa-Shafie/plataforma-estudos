"""A API nunca escuta fora do próprio computador (ADR 0023): de fora, só pelo túnel."""

from __future__ import annotations

import importlib.util
import os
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


def test_a_configuracao_do_arquivo_entra_no_ambiente_antes_de_subir(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    servir = _carregar()
    ambiente: dict[str, str] = {}
    monkeypatch.setattr(os, "environ", ambiente)
    visto: list[str | None] = []
    monkeypatch.setattr(
        servir.uvicorn, "run", lambda *args, **kwargs: visto.append(ambiente.get("ESTUDOS_FUSO"))
    )
    arquivo = tmp_path / "ambiente.env"
    arquivo.write_text("ESTUDOS_FUSO=UTC\n", encoding="utf-8")

    servir.main(["--ambiente", str(arquivo)])

    assert visto == ["UTC"]


def test_arquivo_de_configuracao_que_nao_existe_nao_sobe_o_servidor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    servir = _carregar()
    chamadas: list[dict[str, Any]] = []
    monkeypatch.setattr(servir.uvicorn, "run", lambda *args, **kwargs: chamadas.append(kwargs))

    with pytest.raises(SystemExit):
        servir.main(["--ambiente", str(tmp_path / "nao-existe.env")])

    assert chamadas == []
