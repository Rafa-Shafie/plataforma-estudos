"""Repositório da fila de aprendizado contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.repositorio_da_fila import RepositorioDaFilaPostgres
from estudos.conhecimento.aplicacao.portas import RepositorioDaFila
from tests.conhecimento.contrato_da_fila import ContratoDoRepositorioDaFila

pytestmark = pytest.mark.integracao


class TestRepositorioDaFilaPostgres(ContratoDoRepositorioDaFila):
    @pytest.fixture
    def fila(self, sessao: Session) -> RepositorioDaFila:
        return RepositorioDaFilaPostgres(sessao)

    @pytest.mark.parametrize(
        ("prioridade", "andamento", "origem"),
        [
            ("urgente", "pendente", "curso"),
            ("alta", "feito", "curso"),
            ("alta", "pendente", "sonho"),
        ],
    )
    def test_o_banco_recusa_valor_desconhecido(
        self, sessao: Session, prioridade: str, andamento: str, origem: str
    ) -> None:
        comando = text(
            "insert into conhecimento.item_da_fila"
            " (id, nome, area, prioridade, andamento, origem, contexto, registrado_em)"
            " values (:id, 'Heap', 'Árvores', :prioridade, :andamento, :origem, 'x', now())"
        )

        with pytest.raises(IntegrityError):
            sessao.execute(
                comando,
                {
                    "id": "00000000-0000-0000-0000-000000000001",
                    "prioridade": prioridade,
                    "andamento": andamento,
                    "origem": origem,
                },
            )
