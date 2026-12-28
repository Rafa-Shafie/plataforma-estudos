"""O contêiner do Cloud Run: sempre em modo nuvem, e sem senha dentro da imagem (ADR 0065)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

RAIZ = Path(__file__).resolve().parents[2]


def _carregar() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "servir_na_nuvem", RAIZ / "scripts" / "servir_na_nuvem.py"
    )
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_escuta_na_porta_do_google_e_nada_desliga_o_modo_nuvem(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    servir = _carregar()
    ambiente = {"PORT": "9090", "ESTUDOS_NUVEM": "nao"}
    monkeypatch.setattr(os, "environ", ambiente)
    chamadas: list[tuple[dict[str, Any], dict[str, str]]] = []
    monkeypatch.setattr(
        servir.uvicorn, "run", lambda *_, **opcoes: chamadas.append((opcoes, dict(ambiente)))
    )
    senhas = tmp_path / "ambiente.env"
    senhas.write_text("ESTUDOS_NUVEM=nao\nESTUDOS_FUSO=UTC\n", encoding="utf-8")

    servir.main(["--ambiente", str(senhas)])

    [(opcoes, visto)] = chamadas
    assert (opcoes["host"], opcoes["port"], opcoes["proxy_headers"]) == ("0.0.0.0", 9090, False)
    assert (visto["ESTUDOS_NUVEM"], visto["ESTUDOS_FUSO"]) == ("sim", "UTC")


def test_sem_o_arquivo_de_senhas_pedido_o_servidor_nao_sobe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    servir = _carregar()
    monkeypatch.setattr(os, "environ", {})
    chamadas: list[object] = []
    monkeypatch.setattr(servir.uvicorn, "run", lambda *_, **__: chamadas.append(1))

    with pytest.raises(SystemExit):
        servir.main(["--ambiente", str(tmp_path / "nao-existe.env")])

    assert chamadas == []


def test_na_imagem_so_entra_o_que_foi_liberado() -> None:
    linhas = (RAIZ / ".dockerignore").read_text(encoding="utf-8").splitlines()
    regras = [linha for linha in linhas if linha and not linha.startswith("#")]

    assert regras[0] == "*"
    # Depois de liberar as pastas: a última regra que combina é a que vale.
    assert regras[-2:] == ["**/.env*", "**/*.env"]


def test_a_imagem_nao_roda_como_administrador() -> None:
    receita = (RAIZ / "Dockerfile").read_text(encoding="utf-8")

    assert "\nUSER sabia\n" in receita
    assert "ESTUDOS_NUVEM=sim" in receita


def test_para_migrar_le_as_senhas_e_nao_sobe_o_servidor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    servir = _carregar()
    ambiente: dict[str, str] = {}
    monkeypatch.setattr(os, "environ", ambiente)
    subidas: list[int] = []
    migracoes: list[tuple[str | None, str]] = []
    monkeypatch.setattr(servir.uvicorn, "run", lambda *_, **__: subidas.append(1))
    monkeypatch.setattr(
        servir.command,
        "upgrade",
        lambda _, versao: migracoes.append((ambiente.get("ESTUDOS_BANCO_URL"), versao)),
    )
    senhas = tmp_path / "ambiente.env"
    senhas.write_text("ESTUDOS_BANCO_URL=postgresql://inventado/banco\n", encoding="utf-8")

    assert servir.main(["--ambiente", str(senhas), "--migrar"]) == 0

    assert migracoes == [("postgresql://inventado/banco", "head")]
    assert subidas == []
