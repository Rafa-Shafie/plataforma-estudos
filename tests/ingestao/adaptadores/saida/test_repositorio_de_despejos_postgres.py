"""Repositório de despejos contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.ingestao.adaptadores.saida.repositorio_de_despejos import (
    RepositorioDeDespejosPostgres,
)
from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from tests.ingestao.contrato_da_listagem import ContratoDaListagemDeDespejos
from tests.ingestao.contrato_repositorios import ContratoDoRepositorioDeDespejos

pytestmark = pytest.mark.integracao


class TestListagemDeDespejosPostgres(ContratoDaListagemDeDespejos):
    @pytest.fixture
    def despejos(self, sessao: Session) -> RepositorioDeDespejos:
        return RepositorioDeDespejosPostgres(sessao)


class TestRepositorioDeDespejosPostgres(ContratoDoRepositorioDeDespejos):
    @pytest.fixture
    def despejos(self, sessao: Session) -> RepositorioDeDespejos:
        return RepositorioDeDespejosPostgres(sessao)
