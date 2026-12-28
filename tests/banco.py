"""Apoio dos testes de integração: migrações do Alembic aplicadas a um banco de teste."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, text

RAIZ_DO_PROJETO = Path(__file__).resolve().parents[1]

TABELAS = (
    "conhecimento.conceito, conhecimento.prerequisito, "
    "pratica.card, pratica.card_versao, pratica.revisao, "
    "pratica.politica_de_aprovacao, "
    "curriculo.curso, curriculo.modulo, curriculo.material, curriculo.modulo_conceito, "
    "pratica.curso_em_foco, pratica.meta_do_espaco, conhecimento.area_do_espaco, "
    "ingestao.despejo, ingestao.proposta_do_despejo, avaliacao.resposta, plataforma.outbox, "
    "conhecimento.item_da_fila, pratica.duvida, pratica.tentativa, avaliacao.resultado, "
    "pratica.area_em_foco, pratica.lembrete, pratica.inscricao_de_aviso"
)


def configuracao_do_alembic(conexao: Connection) -> Config:
    """O Alembic roda na conexão entregue, sem precisar da variável ESTUDOS_BANCO_URL."""
    configuracao = Config(str(RAIZ_DO_PROJETO / "alembic.ini"))
    configuracao.set_main_option("script_location", str(RAIZ_DO_PROJETO / "migracoes"))
    configuracao.attributes["connection"] = conexao
    return configuracao


def migrar(engine: Engine, destino: str = "head") -> None:
    with engine.begin() as conexao:
        command.upgrade(configuracao_do_alembic(conexao), destino)


def desmigrar(engine: Engine, destino: str = "base") -> None:
    with engine.begin() as conexao:
        command.downgrade(configuracao_do_alembic(conexao), destino)


def limpar_tabelas(engine: Engine) -> None:
    with engine.begin() as conexao:
        conexao.execute(text(f"TRUNCATE {TABELAS} RESTART IDENTITY"))
        # O espaço padrão nasce na migração e nunca sai (ADR 0064).
        conexao.execute(text("DELETE FROM conhecimento.espaco WHERE NOT padrao"))
