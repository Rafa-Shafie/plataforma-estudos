"""A publicação e a montagem na nuvem (ADR 0065): o que dá para conferir sem o Google."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
PUBLICAR = (RAIZ / ".github" / "workflows" / "publicar.yml").read_text(encoding="utf-8")
MONTAR = RAIZ / "nuvem" / "montar.sh"


def test_publicar_so_a_mao_e_so_a_partir_da_main_com_o_ci_verde() -> None:
    gatilhos = PUBLICAR.split("\non:\n")[1].split("\npermissions:")[0]

    assert re.findall(r"^  (\w+):", gatilhos, re.MULTILINE) == ["workflow_dispatch"]
    assert "github.ref == 'refs/heads/main'" in PUBLICAR
    assert "ci.yml/runs?head_sha=$GITHUB_SHA&status=success" in PUBLICAR


def test_a_copia_e_as_migracoes_vem_antes_da_troca_de_versao() -> None:
    ordem = [
        PUBLICAR.index(trecho)
        for trecho in (
            "gcloud run jobs execute sabia-copia",
            "gcloud run jobs execute sabia-migrar",
            "gcloud run deploy sabia",
        )
    ]

    assert ordem == sorted(ordem)


def test_o_servico_fica_fechado_com_no_maximo_uma_instancia() -> None:
    assert "--max-instances=1" in PUBLICAR
    assert "--min-instances=0" in PUBLICAR
    assert "--cpu-throttling" in PUBLICAR
    for texto in (PUBLICAR, MONTAR.read_text(encoding="utf-8")):
        assert "--allow-unauthenticated" not in texto
        assert "--no-invoker-iam-check" not in texto
        assert "allUsers" not in texto


def test_nenhum_identificador_do_google_esta_no_repositorio() -> None:
    for texto in (PUBLICAR, MONTAR.read_text(encoding="utf-8")):
        assert not re.search(r"[a-z0-9-]+@[a-z0-9-]+\.iam\.gserviceaccount\.com", texto)
        assert not re.search(r"projects/\d", texto)
        assert "run.app" not in texto


def test_a_limpeza_das_imagens_guarda_as_ultimas() -> None:
    regras = json.loads((RAIZ / "nuvem" / "limpeza.json").read_text(encoding="utf-8"))

    assert {regra["action"]["type"] for regra in regras} == {"Keep", "Delete"}


def test_o_script_de_montagem_nao_tem_erro_de_escrita() -> None:
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("precisa do bash")
    # Pelo stdin: no Windows o caminho do arquivo nem sempre é entendido pelo bash.
    rodada = subprocess.run(
        [bash, "-n"], input=MONTAR.read_bytes(), capture_output=True, check=False
    )

    assert rodada.returncode == 0, rodada.stderr.decode(errors="replace")
