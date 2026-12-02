"""O outbox grava os eventos na transação de quem chama (ADR 0006)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.plataforma.persistencia.outbox import PublicadorNoOutbox
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=UTC)


def _evento(numero: int, nota: Nota = Nota.BOM) -> RevisaoRegistrada:
    return RevisaoRegistrada(
        ocorreu_em=AGORA,
        card_id=CardId(UUID(int=numero)),
        conceito_id=ConceitoId(UUID(int=99)),
        nota=nota,
        dia_de_estudo=date(2026, 12, 2),
        era_nova=numero == 1,
    )


def test_os_eventos_ficam_pendentes_e_na_ordem_em_que_foram_publicados(sessao: Session) -> None:
    PublicadorNoOutbox(sessao).publicar([_evento(1), _evento(2, Nota.ERREI)])

    linhas = sessao.execute(
        text("select id, tipo, ocorreu_em, dados, publicado_em from plataforma.outbox order by id")
    ).all()

    assert [linha.dados["nota"] for linha in linhas] == ["bom", "errei"]
    assert linhas[0].id < linhas[1].id
    assert {linha.tipo for linha in linhas} == {
        "estudos.pratica.contratos.eventos.RevisaoRegistrada"
    }
    assert all(linha.publicado_em is None for linha in linhas)
    assert linhas[0].ocorreu_em == AGORA
    assert linhas[0].dados["card_id"] == "00000000-0000-0000-0000-000000000001"


def test_sem_eventos_nada_e_gravado(sessao: Session) -> None:
    PublicadorNoOutbox(sessao).publicar([])

    assert sessao.execute(text("select count(*) from plataforma.outbox")).scalar_one() == 0


def _publicar_e_falhar(fabrica: sessionmaker[Session]) -> None:
    with fabrica.begin() as sessao:
        PublicadorNoOutbox(sessao).publicar([_evento(1)])
        raise RuntimeError("deu errado")


def test_se_a_transacao_desfaz_o_evento_desaparece_junto(fabrica: sessionmaker[Session]) -> None:
    with pytest.raises(RuntimeError, match="deu errado"):
        _publicar_e_falhar(fabrica)

    with fabrica() as sessao:
        assert sessao.execute(text("select count(*) from plataforma.outbox")).scalar_one() == 0


def test_confirmada_a_transacao_o_evento_fica(fabrica: sessionmaker[Session]) -> None:
    with fabrica.begin() as sessao:
        PublicadorNoOutbox(sessao).publicar([_evento(1)])

    with fabrica() as sessao:
        assert sessao.execute(text("select count(*) from plataforma.outbox")).scalar_one() == 1
