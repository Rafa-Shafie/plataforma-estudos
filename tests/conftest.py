"""Fixtures compartilhadas. O banco só sobe quando um teste de integração o pede."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from tests.banco import limpar_tabelas, migrar

# Mesma imagem do desenvolvimento local (docker-compose.yml): Postgres com pgvector (ADR 0006).
IMAGEM_DO_BANCO = "pgvector/pgvector:pg17"


@pytest.fixture(scope="session")
def banco() -> Iterator[Engine]:
    """Um Postgres de verdade, num contêiner descartável, com as migrações aplicadas."""
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(IMAGEM_DO_BANCO, driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url())
        migrar(engine)
        yield engine
        engine.dispose()


@pytest.fixture
def fabrica(banco: Engine) -> sessionmaker[Session]:
    """Fábrica de sessões sobre o banco, que começa o teste com as tabelas vazias."""
    limpar_tabelas(banco)
    return sessionmaker(banco, expire_on_commit=False)


@pytest.fixture
def sessao(fabrica: sessionmaker[Session]) -> Iterator[Session]:
    """Uma sessão cuja transação é desfeita no fim do teste (os repositórios não dão commit)."""
    with fabrica() as sessao_do_teste:
        yield sessao_do_teste
        sessao_do_teste.rollback()
