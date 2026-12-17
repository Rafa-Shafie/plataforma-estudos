"""Repositórios de Prática contra um Postgres de verdade (Testcontainers)."""

from __future__ import annotations

from datetime import date
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.repositorio_de_cards import (
    RepositorioDeCardsPostgres,
    TipoDeCardDesconhecido,
)
from estudos.pratica.adaptadores.saida.repositorio_de_revisoes import (
    RepositorioDeRevisoesPostgres,
)
from estudos.pratica.aplicacao.portas import RepositorioDeCards, RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId
from tests.pratica.contrato_dos_tipos_de_card import TERMO, ContratoDosTiposDeCard, card_do_tipo
from tests.pratica.contrato_repositorios import (
    BASE,
    ContratoDoRepositorioDeCards,
    ContratoDoRepositorioDeRevisoes,
    um_card,
    uma_revisao,
)

pytestmark = pytest.mark.integracao


class TestRepositorioDeCardsPostgres(ContratoDoRepositorioDeCards):
    @pytest.fixture
    def cards(self, sessao: Session) -> RepositorioDeCards:
        return RepositorioDeCardsPostgres(sessao)

    def test_o_conteudo_vai_como_json_com_o_tipo_ao_lado(self, sessao: Session) -> None:
        RepositorioDeCardsPostgres(sessao).salvar(um_card(1, frente="O que é um heap?"))

        linha = sessao.execute(
            text("select tipo, conteudo from pratica.card where id = :id"), {"id": UUID(int=1)}
        ).one()

        assert linha.tipo == "pergunta_resposta"
        assert linha.conteudo == {"frente": "O que é um heap?", "verso": "r1"}

    def test_o_banco_recusa_agenda_pela_metade(self, sessao: Session) -> None:
        comando = text(
            "insert into pratica.card (id, conceito_id, tipo, conteudo, origem, situacao,"
            " criado_em, agenda_vence_em) values (:id, :id, 'pergunta_resposta', '{}', 'manual',"
            " 'ativo', :agora, :agora)"
        )

        with pytest.raises(IntegrityError, match="ck_card_agenda_completa"):
            sessao.execute(comando, {"id": UUID(int=1), "agora": BASE})

    def test_o_banco_recusa_situacao_desconhecida(self, sessao: Session) -> None:
        comando = text(
            "insert into pratica.card (id, conceito_id, tipo, conteudo, origem, situacao,"
            " criado_em) values (:id, :id, 'pergunta_resposta', '{}', 'manual', 'xyz', :agora)"
        )

        with pytest.raises(IntegrityError, match="ck_card_situacao"):
            sessao.execute(comando, {"id": UUID(int=1), "agora": BASE})

    def test_tipo_de_card_que_o_codigo_nao_conhece_e_um_erro_claro(self, sessao: Session) -> None:
        sessao.execute(
            text(
                "insert into pratica.card (id, conceito_id, tipo, conteudo, origem, situacao,"
                " criado_em) values (:id, :id, 'lacuna', '{}', 'manual', 'ativo', :agora)"
            ),
            {"id": UUID(int=1), "agora": BASE},
        )

        with pytest.raises(TipoDeCardDesconhecido, match="lacuna"):
            RepositorioDeCardsPostgres(sessao).obter(CardId(UUID(int=1)))


class TestRepositorioDeRevisoesPostgres(ContratoDoRepositorioDeRevisoes):
    @pytest.fixture
    def revisoes(self, sessao: Session) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesPostgres(sessao)

    def test_a_revisao_fica_gravada_por_inteiro(self, sessao: Session) -> None:
        RepositorioDeRevisoesPostgres(sessao).registrar(
            uma_revisao(1, date(2026, 12, 2), era_nova=True)
        )

        linha = sessao.execute(
            text("select * from pratica.revisao where id = :id"), {"id": UUID(int=1)}
        ).one()

        assert linha.card_id == UUID(int=1)
        assert linha.nota == "bom"
        assert linha.revisada_em == BASE
        assert linha.dia_de_estudo == date(2026, 12, 2)
        assert linha.era_nova is True


class TestTiposDeCardPostgres(ContratoDosTiposDeCard):
    @pytest.fixture
    def cards(self, sessao: Session) -> RepositorioDeCards:
        return RepositorioDeCardsPostgres(sessao)

    def test_o_json_guarda_os_campos_extras_ao_lado_da_frente_e_do_verso(
        self, sessao: Session
    ) -> None:
        RepositorioDeCardsPostgres(sessao).salvar(card_do_tipo(2, TERMO))

        tipo, conteudo = sessao.execute(
            text("SELECT tipo, conteudo FROM pratica.card WHERE id = :id"),
            {"id": UUID(int=2)},
        ).one()

        assert tipo == "termo"
        assert conteudo["como_funciona"] == TERMO.como_funciona
        assert conteudo["onde_aparece"] == TERMO.onde_aparece
