"""Todo erro de regra tem um status HTTP; se não tivesse, viraria um 500 sem explicação."""

from __future__ import annotations

import inspect
from types import ModuleType

import pytest

from estudos.compartilhado.erros import ErroDeAplicacao, ErroDeDominio
from estudos.conhecimento.adaptadores.entrada.rest import ERROS_HTTP as ERROS_DE_CONHECIMENTO
from estudos.conhecimento.aplicacao import erros as aplicacao_de_conhecimento
from estudos.conhecimento.dominio import erros as dominio_de_conhecimento
from estudos.pratica.adaptadores.entrada.rest import ERROS_HTTP as ERROS_DE_PRATICA
from estudos.pratica.aplicacao import erros as aplicacao_de_pratica
from estudos.pratica.dominio import erros as dominio_de_pratica
from estudos.pratica.dominio.erros import ParametrosDeRevisaoInvalidos

MODULOS_DE_ERROS = (
    dominio_de_conhecimento,
    aplicacao_de_conhecimento,
    dominio_de_pratica,
    aplicacao_de_pratica,
)

# Configuração errada derruba a API ao subir (ver `Configuracao`); não é uma resposta ao Rafael.
SEM_RESPOSTA_HTTP = {ParametrosDeRevisaoInvalidos}


def _erros_de_regra(modulo: ModuleType) -> set[type[Exception]]:
    return {
        classe
        for _, classe in inspect.getmembers(modulo, inspect.isclass)
        if issubclass(classe, ErroDeDominio | ErroDeAplicacao)
        and classe.__module__ == modulo.__name__
    }


@pytest.mark.parametrize("modulo", MODULOS_DE_ERROS, ids=lambda modulo: modulo.__name__)
def test_todo_erro_de_regra_tem_status_http(modulo: ModuleType) -> None:
    mapeados = {**ERROS_DE_CONHECIMENTO, **ERROS_DE_PRATICA}.keys()

    sem_status = _erros_de_regra(modulo) - SEM_RESPOSTA_HTTP - set(mapeados)

    nomes = sorted(classe.__name__ for classe in sem_status)
    assert not sem_status, f"Sem status HTTP em ERROS_HTTP (rest.py do contexto): {nomes}"


def test_so_erros_de_regra_estao_na_tabela() -> None:
    todos = set().union(*(_erros_de_regra(modulo) for modulo in MODULOS_DE_ERROS))

    desconhecidos = set(ERROS_DE_CONHECIMENTO) | set(ERROS_DE_PRATICA)

    assert desconhecidos <= todos
