"""Garante que o esqueleto do monólito modular existe como o ADR 0003 descreve."""

from __future__ import annotations

from pathlib import Path

import pytest

import estudos

RAIZ_DO_PACOTE = Path(estudos.__file__).resolve().parent

CONTEXTOS = ("conhecimento", "pratica", "avaliacao", "ingestao", "curriculo")
PACOTES_DE_CADA_CONTEXTO = (
    "dominio",
    "aplicacao",
    "adaptadores",
    "adaptadores/entrada",
    "adaptadores/saida",
    "contratos",
)


@pytest.mark.parametrize("contexto", CONTEXTOS)
@pytest.mark.parametrize("pacote", PACOTES_DE_CADA_CONTEXTO)
def test_cada_contexto_tem_as_camadas(contexto: str, pacote: str) -> None:
    assert (RAIZ_DO_PACOTE / contexto / pacote / "__init__.py").is_file()


@pytest.mark.parametrize("pacote", ["compartilhado", "plataforma"])
def test_pacotes_de_apoio_existem(pacote: str) -> None:
    assert (RAIZ_DO_PACOTE / pacote / "__init__.py").is_file()


def test_nao_ha_contexto_fora_da_lista() -> None:
    encontrados = {
        pasta.name
        for pasta in RAIZ_DO_PACOTE.iterdir()
        if pasta.is_dir() and (pasta / "__init__.py").is_file()
    }
    esperados = {*CONTEXTOS, "compartilhado", "plataforma"}
    assert encontrados == esperados, (
        "Contexto novo exige ADR e atualização do .importlinter e deste teste."
    )
