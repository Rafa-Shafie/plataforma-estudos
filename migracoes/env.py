"""Ambiente do Alembic: os modelos de cada contexto são a fonte do esquema do banco."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection, create_engine, pool

from estudos.avaliacao.adaptadores.saida.modelos import Base as BaseDeAvaliacao
from estudos.conhecimento.adaptadores.saida.modelos import Base as BaseDeConhecimento
from estudos.curriculo.adaptadores.saida.modelos import Base as BaseDeCurriculo
from estudos.ingestao.adaptadores.saida.modelos import Base as BaseDeIngestao
from estudos.plataforma.persistencia.outbox import Base as BaseDaPlataforma
from estudos.plataforma.persistencia.sessao import url_do_banco
from estudos.pratica.adaptadores.saida.modelos import Base as BaseDePratica

configuracao = context.config
if configuracao.config_file_name is not None:
    # disable_existing_loggers=False: sem isso, rodar a migração apaga o log dos testes.
    fileConfig(configuracao.config_file_name, disable_existing_loggers=False)

METADADOS = [
    BaseDeConhecimento.metadata,
    BaseDePratica.metadata,
    BaseDeIngestao.metadata,
    BaseDeAvaliacao.metadata,
    BaseDeCurriculo.metadata,
    BaseDaPlataforma.metadata,
]
ESQUEMAS = {metadados.schema for metadados in METADADOS}


def _incluir(nome: str | None, tipo: str, nome_pai: dict[str, str | None]) -> bool:
    """Só olha os esquemas deste sistema, ignorando o que o servidor mantém por conta própria."""
    if tipo == "schema":
        return nome in ESQUEMAS
    return True


def _executar(conexao: Connection) -> None:
    context.configure(
        connection=conexao,
        target_metadata=METADADOS,
        include_schemas=True,
        include_name=_incluir,
    )
    with context.begin_transaction():
        context.run_migrations()


def rodar_online() -> None:
    # Os testes entregam uma conexão pronta; fora deles, a URL vem do ambiente.
    conexao_pronta = configuracao.attributes.get("connection")
    if conexao_pronta is not None:
        _executar(conexao_pronta)
        return
    engine = create_engine(url_do_banco(), poolclass=pool.NullPool)
    with engine.connect() as conexao:
        _executar(conexao)


if context.is_offline_mode():
    raise RuntimeError("Use as migrações com o banco ligado (sem --sql).")
rodar_online()
