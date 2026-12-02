"""Conexão com o Postgres: um engine por processo e uma sessão por caso de uso.

A transação é aberta e fechada por quem chama o caso de uso (a rota REST, a ferramenta MCP
ou a tarefa agendada), com `with fabrica.begin() as sessao:`. Os repositórios e o outbox só
usam a sessão recebida, então tudo o que um caso de uso grava entra ou sai junto.
"""

from __future__ import annotations

import os

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

VARIAVEL_DA_URL = "ESTUDOS_BANCO_URL"


class BancoNaoConfigurado(RuntimeError):
    """A variável de ambiente com a URL do banco não está definida."""


def url_do_banco() -> str:
    url = os.environ.get(VARIAVEL_DA_URL)
    if not url:
        raise BancoNaoConfigurado(
            f"Defina {VARIAVEL_DA_URL}, por exemplo postgresql+psycopg://usuario:senha@host/banco."
        )
    return url


def criar_engine(url: str) -> Engine:
    # pool_pre_ping: o Neon dorme quando ocioso, e a conexão velha precisa ser descartada.
    return create_engine(url, pool_pre_ping=True)


def criar_fabrica_de_sessoes(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)
