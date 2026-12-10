"""Os arquivos dos serviços do Windows (ADR 0041): o que dá para conferir sem instalar."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree

import pytest

PASTA = Path(__file__).resolve().parents[2] / "scripts" / "windows"
SERVICOS = ["estudos-api", "estudos-tunel"]


def _servico(nome: str) -> ElementTree.Element:
    return ElementTree.parse(PASTA / "servicos" / f"{nome}.xml").getroot()


@pytest.mark.parametrize("nome", SERVICOS)
def test_cada_servico_liga_sozinho_e_volta_se_cair(nome: str) -> None:
    servico = _servico(nome)

    assert servico.findtext("id") == nome
    assert servico.findtext("startmode") == "Automatic"
    assert [queda.get("action") for queda in servico.findall("onfailure")] == ["restart"] * 3


@pytest.mark.parametrize("nome", SERVICOS)
def test_o_arquivo_do_servico_nao_guarda_segredo(nome: str) -> None:
    texto = (PASTA / "servicos" / f"{nome}.xml").read_text(encoding="utf-8")

    assert "<env" not in texto
    assert "postgresql" not in texto


def test_a_api_le_a_configuracao_do_arquivo_e_o_tunel_so_do_config() -> None:
    api = _servico("estudos-api").findtext("arguments") or ""
    tunel = _servico("estudos-tunel").findtext("arguments") or ""

    assert "scripts\\servir.py --ambiente" in api
    # Sem o nome do túnel no fim: procurar pelo nome exigiria a credencial da conta (cert.pem).
    assert tunel.endswith(" run")


@pytest.mark.parametrize("script", sorted(p.name for p in PASTA.glob("*.ps1")))
def test_os_scripts_do_powershell_tem_a_marca_do_utf8(script: str) -> None:
    # Sem ela o PowerShell 5.1 lê os acentos errado, e alguns viram aspas.
    assert (PASTA / script).read_bytes().startswith(b"\xef\xbb\xbf")
