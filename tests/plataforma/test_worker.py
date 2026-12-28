"""O Worker que fica na frente do Cloud Run (ADR 0065): os testes dele são em JavaScript."""

from __future__ import annotations

import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parents[2] / "nuvem" / "worker"


def test_o_worker_passa_nos_testes_dele() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("precisa do Node")
    rodada = subprocess.run(
        [node, "--test", str(PASTA / "worker.test.mjs")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rodada.returncode == 0, rodada.stdout + rodada.stderr


def test_o_worker_nao_ganha_endereco_proprio_nem_guarda_endereco_no_repositorio() -> None:
    configuracao = tomllib.loads((PASTA / "wrangler.toml").read_text(encoding="utf-8"))

    assert configuracao["workers_dev"] is False
    assert configuracao["preview_urls"] is False
    # Os endereços são ligados no painel: este repositório é público.
    assert not {"route", "routes", "vars"} & configuracao.keys()
