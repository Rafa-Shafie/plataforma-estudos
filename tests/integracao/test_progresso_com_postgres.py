"""O Progresso de ponta a ponta no Postgres: responder pela API e ver os números (ADR 0049)."""

from __future__ import annotations

from datetime import time

import pytest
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


def test_abrir_duas_vezes_nao_conta_em_dobro(fabrica: sessionmaker[Session]) -> None:
    aplicacao = Aplicacao(
        fabrica=fabrica,
        relogio=RelogioFixo(MEIO_DIA),
        ids=GeradorDeIdsSequencial(),
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
    )
    cliente = cliente_local(criar_app(aplicacao.transacao))
    feito = cliente.post("/api/propostas", json=PROPOSTA).json()
    cliente.post(f"/api/conceitos/{feito['conceito_id']}/aprovar-com-cards")
    [card] = cliente.get("/api/sessao").json()["novos"]
    cliente.post(
        f"/api/cards/{card['card_id']}/resposta", json={"nota": "bom", "confianca": "chutando"}
    )

    cliente.get("/api/progresso")
    progresso = cliente.get("/api/progresso").json()

    assert progresso["volumes"]["ano"] == {"respostas": 1, "cards": 1, "novos": 1}
    assert [a["area"] for a in progresso["areas"]] == ["Árvores"]
    assert progresso["achava_que_nao"]["total"] == 1
    retrospectiva = cliente.get("/api/retrospectiva", params={"ano": 2026}).json()
    assert retrospectiva["volume"] == {"respostas": 1, "cards": 1, "novos": 1}
    assert retrospectiva["dias_com_revisao"] == 1
    with fabrica() as sessao:
        guardadas = sessao.execute(text("select count(*) from avaliacao.resposta")).scalar_one()
    assert guardadas == 1
