"""As migrações do Alembic e os modelos do código precisam descrever o mesmo banco."""

from __future__ import annotations

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine, MetaData, inspect

from estudos.avaliacao.adaptadores.saida.modelos import Base as BaseDeAvaliacao
from estudos.conhecimento.adaptadores.saida.modelos import Base as BaseDeConhecimento
from estudos.curriculo.adaptadores.saida.modelos import Base as BaseDeCurriculo
from estudos.ingestao.adaptadores.saida.modelos import Base as BaseDeIngestao
from estudos.plataforma.persistencia.outbox import Base as BaseDaPlataforma
from estudos.pratica.adaptadores.saida.modelos import Base as BaseDePratica
from tests.banco import desmigrar, limpar_tabelas, migrar

pytestmark = pytest.mark.integracao

ESQUEMAS = {"conhecimento", "pratica", "ingestao", "avaliacao", "plataforma", "curriculo"}


def _todos_os_modelos() -> MetaData:
    unido = MetaData()
    for base in (
        BaseDeConhecimento,
        BaseDePratica,
        BaseDeIngestao,
        BaseDeAvaliacao,
        BaseDeCurriculo,
        BaseDaPlataforma,
    ):
        for tabela in base.metadata.tables.values():
            tabela.to_metadata(unido)
    return unido


def _so_os_esquemas_do_sistema(nome: str | None, tipo: str, _pai: dict[str, str | None]) -> bool:
    return nome in ESQUEMAS if tipo == "schema" else True


def test_o_banco_migrado_e_igual_aos_modelos_do_codigo(banco: Engine) -> None:
    with banco.connect() as conexao:
        contexto = MigrationContext.configure(
            conexao,
            opts={"include_schemas": True, "include_name": _so_os_esquemas_do_sistema},
        )

        diferencas = compare_metadata(contexto, _todos_os_modelos())

    assert diferencas == []


def test_a_migracao_pode_ser_desfeita_e_refeita(banco: Engine) -> None:
    desmigrar(banco)
    assert ESQUEMAS.isdisjoint(inspect(banco).get_schema_names())

    migrar(banco)
    limpar_tabelas(banco)  # se alguma tabela faltasse, o TRUNCATE falharia aqui
    assert set(inspect(banco).get_schema_names()) >= ESQUEMAS
