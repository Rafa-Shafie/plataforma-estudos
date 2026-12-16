"""Desfazer a última resposta de ponta a ponta no Postgres, com o FSRS de verdade (ADR 0032)."""

from __future__ import annotations

from datetime import time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from estudos.plataforma.api import criar_app
from estudos.plataforma.composicao import Aplicacao
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.plataforma.api_em_memoria import cliente_local
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao

PROPOSTA = {
    "nome": "Heap",
    "area": "Árvores",
    "cards": [{"frente": "O que é um heap?", "verso": "Árvore com a propriedade de heap."}],
}


def _sistema(fabrica: sessionmaker[Session]) -> tuple[TestClient, RelogioFixo]:
    relogio = RelogioFixo(MEIO_DIA)
    aplicacao = Aplicacao(
        fabrica=fabrica,
        relogio=relogio,
        ids=GeradorDeIdsSequencial(),
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
    )
    cliente = cliente_local(criar_app(aplicacao.transacao))
    feito = cliente.post("/api/propostas", json=PROPOSTA).json()
    cliente.post(f"/api/conceitos/{feito['conceito_id']}/aprovar-com-cards")
    return cliente, relogio


def test_desfazer_a_primeira_resposta_devolve_o_card_novo_e_nao_conta(
    fabrica: sessionmaker[Session],
) -> None:
    cliente, relogio = _sistema(fabrica)
    [card] = cliente.get("/api/sessao").json()["novos"]
    resposta = cliente.post(f"/api/cards/{card['card_id']}/resposta", json={"nota": "bom"}).json()
    assert cliente.get("/api/progresso").json()["volumes"]["hoje"]["respostas"] == 1
    relogio.avancar(timedelta(seconds=30))

    desfeita = cliente.post(f"/api/revisoes/{resposta['revisao_id']}/desfazer")

    assert desfeita.status_code == 204
    sessao = cliente.get("/api/sessao").json()
    assert [c["card_id"] for c in sessao["novos"]] == [card["card_id"]]
    assert sessao["novos_hoje"] == 0
    progresso = cliente.get("/api/progresso").json()
    assert progresso["volumes"]["ano"] == {"respostas": 0, "cards": 0, "novos": 0}
    with fabrica() as sessao_do_banco:
        revisao = sessao_do_banco.execute(
            text("select anulada_em, agenda_anterior_guardada from pratica.revisao")
        ).one()
        respostas = sessao_do_banco.execute(
            text(
                "select count(*) filter (where anulada_em is not null), count(*)"
                " from avaliacao.resposta"
            )
        ).one()
        eventos = (
            sessao_do_banco.execute(text("select tipo from plataforma.outbox order by id"))
            .scalars()
            .all()
        )
    assert revisao.anulada_em is not None  # a revisão continua lá, só marcada
    assert revisao.agenda_anterior_guardada
    assert tuple(respostas) == (1, 1)
    assert eventos == ["pratica.revisao_registrada.v3", "pratica.revisao_desfeita.v1"]


def test_desfazer_a_segunda_resposta_volta_a_agenda_da_primeira(
    fabrica: sessionmaker[Session],
) -> None:
    cliente, relogio = _sistema(fabrica)
    [card] = cliente.get("/api/sessao").json()["novos"]
    primeira = cliente.post(f"/api/cards/{card['card_id']}/resposta", json={"nota": "facil"}).json()
    relogio.avancar(timedelta(days=60))
    [vencido] = cliente.get("/api/sessao").json()["vencidos"]
    segunda = cliente.post(
        f"/api/cards/{vencido['card_id']}/resposta", json={"nota": "errei"}
    ).json()
    assert cliente.get("/api/sessao").json()["vencidos"] == []

    cliente.post(f"/api/revisoes/{segunda['revisao_id']}/desfazer")

    # A agenda é a da primeira resposta (que já venceu): o card volta a estar vencido.
    [de_volta] = cliente.get("/api/sessao").json()["vencidos"]
    assert de_volta["card_id"] == card["card_id"]
    assert primeira["revisao_id"] != segunda["revisao_id"]


def test_so_a_ultima_resposta_se_desfaz_no_banco(fabrica: sessionmaker[Session]) -> None:
    cliente, _ = _sistema(fabrica)
    [card] = cliente.get("/api/sessao").json()["novos"]
    primeira = cliente.post(f"/api/cards/{card['card_id']}/resposta", json={"nota": "errei"}).json()
    cliente.post(f"/api/cards/{card['card_id']}/resposta", json={"nota": "bom"})

    recusada = cliente.post(f"/api/revisoes/{primeira['revisao_id']}/desfazer")

    assert recusada.status_code == 409
