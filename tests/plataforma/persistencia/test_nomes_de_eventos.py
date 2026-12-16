"""Cada evento tem um nome fixo e versionado no outbox (ADR 0038)."""

from __future__ import annotations

import dataclasses
import importlib
import pkgutil
from datetime import UTC, datetime

import pytest

import estudos
from estudos.compartilhado.evento import EventoDeDominio
from estudos.plataforma.persistencia.outbox import (
    NOMES_DOS_EVENTOS,
    EventoSemNome,
    serializar_evento,
)

# O formato de cada versão, inclusive as que já saíram de uso: o outbox ainda pode tê-las.
# Mudou um campo? Não edite a linha: crie a versão seguinte do nome.
FORMATOS = {
    "pratica.revisao_registrada.v1": {
        "ocorreu_em",
        "card_id",
        "conceito_id",
        "nota",
        "dia_de_estudo",
        "era_nova",
    },
    # ADR 0037: a confiança marcada antes de revelar.
    "pratica.revisao_registrada.v2": {
        "ocorreu_em",
        "card_id",
        "conceito_id",
        "nota",
        "dia_de_estudo",
        "era_nova",
        "confianca",
    },
    # ADR 0052: qual revisão foi, para a resposta poder ser desfeita.
    "pratica.revisao_registrada.v3": {
        "ocorreu_em",
        "card_id",
        "conceito_id",
        "nota",
        "dia_de_estudo",
        "era_nova",
        "confianca",
        "revisao_id",
    },
    "pratica.revisao_desfeita.v1": {"ocorreu_em", "revisao_id", "card_id", "conceito_id"},
    # ADR 0054: o caderno de erros.
    "pratica.tentativa_confirmada.v1": {
        "ocorreu_em",
        "tentativa_id",
        "conceito_id",
        "fonte",
        "acertou",
        "tipo_de_erro",
        "confianca",
        "feita_em",
    },
    "pratica.tentativa_anulada.v1": {"ocorreu_em", "tentativa_id", "conceito_id"},
}


def _eventos_publicados_pelos_contextos() -> set[type[EventoDeDominio]]:
    for modulo in pkgutil.walk_packages(estudos.__path__, "estudos."):
        if ".contratos" in modulo.name:
            importlib.import_module(modulo.name)
    return {
        classe
        for classe in EventoDeDominio.__subclasses__()
        if classe.__module__.startswith("estudos.")
    }


def test_todo_evento_publicado_tem_nome() -> None:
    sem_nome = _eventos_publicados_pelos_contextos() - NOMES_DOS_EVENTOS.keys()

    assert not sem_nome, f"Dê um nome em NOMES_DOS_EVENTOS: {sorted(c.__name__ for c in sem_nome)}"


def test_os_nomes_nao_se_repetem() -> None:
    assert len(set(NOMES_DOS_EVENTOS.values())) == len(NOMES_DOS_EVENTOS)


def test_mudar_o_formato_de_um_evento_exige_versao_nova() -> None:
    atuais = {
        nome: {campo.name for campo in dataclasses.fields(classe)}
        for classe, nome in NOMES_DOS_EVENTOS.items()
    }

    assert atuais == {nome: FORMATOS.get(nome) for nome in atuais}


def test_evento_sem_nome_nao_entra_no_outbox() -> None:
    @dataclasses.dataclass(frozen=True, kw_only=True)
    class Anonimo(EventoDeDominio):
        pass

    with pytest.raises(EventoSemNome):
        serializar_evento(Anonimo(ocorreu_em=datetime(2026, 12, 7, tzinfo=UTC)))
