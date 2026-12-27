"""A API de ponta a ponta sobre o Postgres real, com o FSRS de verdade (ADR 0023)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from estudos.compartilhado.evento import EventoDeDominio, PublicadorDeEventos
from estudos.plataforma.api import criar_app, criar_app_do_ambiente
from estudos.plataforma.composicao import Aplicacao
from estudos.plataforma.persistencia.outbox import PublicadorNoOutbox
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.plataforma.api_em_memoria import cliente_local
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao

CARDS = {
    "cards": [
        {"frente": "O que é um heap?", "verso": "Árvore com a propriedade de heap."},
        {"frente": "Custo de inserir num heap?", "verso": "O(log n)."},
        {"frente": "Custo de achar o menor?", "verso": "O(1)."},
    ]
}


class _PublicadorQueFalha:
    def publicar(self, eventos: Sequence[EventoDeDominio]) -> None:
        raise RuntimeError("o outbox caiu")


def _publicador_que_falha(_sessao: Session) -> PublicadorDeEventos:
    return _PublicadorQueFalha()


def _aplicacao(
    fabrica: sessionmaker[Session],
    relogio: RelogioFixo,
    ids: GeradorDeIdsSequencial,
    *,
    publicador_falha: bool = False,
) -> Aplicacao:
    publicador: Callable[[Session], PublicadorDeEventos] = (
        _publicador_que_falha if publicador_falha else PublicadorNoOutbox
    )
    return Aplicacao(
        fabrica=fabrica,
        relogio=relogio,
        ids=ids,
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            meta_de_novos_por_dia=2, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
        publicador_da_sessao=publicador,
    )


def _preparar_cards_ativos(cliente: TestClient) -> list[str]:
    conceito_id = cliente.post("/api/conceitos", json={"nome": "Heap", "area": "Árvores"}).json()[
        "id"
    ]
    assert cliente.post(f"/api/conceitos/{conceito_id}/aprovar").status_code == 204
    ids: list[str] = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]
    for card_id in ids:
        assert cliente.post(f"/api/cards/{card_id}/aprovar").status_code == 204
    return ids


def test_um_dia_de_estudo_pela_api(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    cliente = cliente_local(criar_app(_aplicacao(fabrica, relogio, ids).transacao))
    card_ids = _preparar_cards_ativos(cliente)

    # Limite de 2 novos por dia, 3 cards aprovados.
    primeira = cliente.get("/api/sessao").json()
    assert [card["card_id"] for card in primeira["novos"]] == card_ids[:2]
    assert primeira["vencidos"] == []

    resposta = cliente.post(f"/api/cards/{card_ids[0]}/resposta", json={"nota": "bom"})
    assert resposta.status_code == 200
    assert datetime.fromisoformat(resposta.json()["vence_em"]) == MEIO_DIA + timedelta(minutes=10)

    depois = cliente.get("/api/sessao").json()
    assert [card["card_id"] for card in depois["novos"]] == [card_ids[1]]  # sobrou 1 do limite
    assert depois["vencidos"] == []

    relogio.avancar(timedelta(minutes=10))
    dez_minutos_depois = cliente.get("/api/sessao").json()
    assert [card["card_id"] for card in dez_minutos_depois["vencidos"]] == [card_ids[0]]

    # O evento da resposta foi gravado no outbox, na mesma transação da revisão.
    with fabrica() as sessao:
        eventos = sessao.execute(text("select tipo, dados from plataforma.outbox")).all()
    assert [evento.tipo for evento in eventos] == ["pratica.revisao_registrada.v3"]
    assert eventos[0].dados["nota"] == "bom"
    assert eventos[0].dados["card_id"] == card_ids[0]
    assert eventos[0].dados["confianca"] is None


def test_um_espaco_novo_separa_a_revisao_no_banco(fabrica: sessionmaker[Session]) -> None:
    """ADR 0064: criar o espaço, a área cair nele, a meta própria e a volta."""
    aplicacao = _aplicacao(fabrica, RelogioFixo(MEIO_DIA), GeradorDeIdsSequencial())
    cliente = cliente_local(criar_app(aplicacao.transacao))
    _preparar_cards_ativos(cliente)
    [padrao] = cliente.get("/api/espacos").json()
    assert (padrao["nome"], padrao["padrao"]) == ("Tecnologia", True)

    ingles = cliente.post("/api/espacos", json={"nome": "Inglês"}).json()["id"]
    criado = cliente.post(
        "/api/propostas",
        json={"nome": "Conectivos", "area": "ingles", "cards": CARDS["cards"]},
    ).json()
    cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar-com-cards")
    cliente.put(f"/api/espacos/{ingles}/meta", json={"meta": 1})

    assert cliente.get("/api/espacos/revisao").json() == [
        {"espaco_id": padrao["id"], "meta_de_novos": 2, "para_revisar": 2},
        {"espaco_id": ingles, "meta_de_novos": 1, "para_revisar": 1},
    ]
    sessao = cliente.get("/api/sessao", params={"espaco_id": ingles}).json()
    assert [card["conceito"] for card in sessao["novos"]] == ["Conectivos"]

    assert cliente.post(f"/api/espacos/{ingles}/remover").status_code == 409
    cliente.put(f"/api/espacos/{padrao['id']}/areas", json={"area": "ingles"})
    assert cliente.post(f"/api/espacos/{ingles}/remover").status_code == 204
    assert [e["nome"] for e in cliente.get("/api/espacos").json()] == ["Tecnologia"]


def test_a_confianca_marcada_fica_na_revisao_e_no_evento(fabrica: sessionmaker[Session]) -> None:
    cliente = cliente_local(
        criar_app(_aplicacao(fabrica, RelogioFixo(MEIO_DIA), GeradorDeIdsSequencial()).transacao)
    )
    card_ids = _preparar_cards_ativos(cliente)

    resposta = cliente.post(
        f"/api/cards/{card_ids[0]}/resposta", json={"nota": "errei", "confianca": "certeza"}
    )

    assert resposta.status_code == 200
    with fabrica() as sessao:
        gravada = sessao.execute(text("select confianca from pratica.revisao")).scalar_one()
        dados = sessao.execute(text("select dados from plataforma.outbox")).scalar_one()
    assert gravada == "certeza"
    assert dados["confianca"] == "certeza"


def test_confianca_fora_dos_quatro_graus_e_recusada(fabrica: sessionmaker[Session]) -> None:
    cliente = cliente_local(
        criar_app(_aplicacao(fabrica, RelogioFixo(MEIO_DIA), GeradorDeIdsSequencial()).transacao)
    )
    card_ids = _preparar_cards_ativos(cliente)

    resposta = cliente.post(
        f"/api/cards/{card_ids[0]}/resposta", json={"nota": "bom", "confianca": "acho"}
    )

    assert resposta.status_code == 422
    with fabrica() as sessao:
        assert sessao.execute(text("select count(*) from pratica.revisao")).scalar_one() == 0


def test_listas_de_aprovacao_leem_do_banco(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    cliente = cliente_local(criar_app(_aplicacao(fabrica, relogio, ids).transacao))
    conceito_id = cliente.post("/api/conceitos", json={"nome": "Heap"}).json()["id"]
    card_ids = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]

    conceitos = cliente.get("/api/conceitos", params={"situacao": "proposto"}).json()
    cards = cliente.get("/api/cards", params={"situacao": "proposto"}).json()

    assert [conceito["id"] for conceito in conceitos] == [conceito_id]
    assert [card["id"] for card in cards] == card_ids
    assert cards[0]["origem"] == "manual"


def test_a_tela_de_aprovacao_sobre_o_banco(fabrica: sessionmaker[Session]) -> None:
    """Conceito e cards na mesma transação, nos dois esquemas (ADR 0025)."""
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    cliente = cliente_local(criar_app(_aplicacao(fabrica, relogio, ids).transacao))
    heap = cliente.post("/api/propostas", json={"nome": "Heap", **CARDS}).json()
    pilha = cliente.post("/api/propostas", json={"nome": "Pilha", **CARDS}).json()

    propostas = cliente.get("/api/propostas").json()
    assert [(p["nome"], len(p["cards"])) for p in propostas] == [("Heap", 3), ("Pilha", 3)]

    editado = cliente.put(f"/api/cards/{heap['card_ids'][0]}", json={"frente": "F?", "verso": "V."})
    assert editado.status_code == 204
    aprovados = cliente.post(f"/api/conceitos/{heap['conceito_id']}/aprovar-com-cards").json()
    assert aprovados == {"ids": heap["card_ids"]}
    assert cliente.post(f"/api/conceitos/{pilha['conceito_id']}/descartar").status_code == 204

    assert cliente.get("/api/propostas").json() == []
    novos = cliente.get("/api/sessao").json()["novos"]  # limite de 2 novos por dia
    assert [(card["frente"], card["verso"]) for card in novos][:1] == [("F?", "V.")]
    with fabrica() as sessao:
        por_situacao: dict[str, int] = dict(
            sessao.execute(
                text("select situacao, count(*) from pratica.card group by situacao")
            ).all()
        )
    assert por_situacao == {"ativo": 3, "descartado": 3}


def test_proposta_recusada_nao_deixa_conceito_no_banco(fabrica: sessionmaker[Session]) -> None:
    cliente = cliente_local(
        criar_app(_aplicacao(fabrica, RelogioFixo(MEIO_DIA), GeradorDeIdsSequencial()).transacao)
    )
    cards_com_um_vazio = {"cards": [*CARDS["cards"], {"frente": "sem verso", "verso": ""}]}

    resposta = cliente.post("/api/propostas", json={"nome": "Heap", **cards_com_um_vazio})

    assert resposta.status_code == 422
    with fabrica() as sessao:
        assert sessao.execute(text("select count(*) from conhecimento.conceito")).scalar_one() == 0
        assert sessao.execute(text("select count(*) from pratica.card")).scalar_one() == 0


def test_se_algo_falha_no_meio_nada_fica_pela_metade(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    cliente_bom = cliente_local(criar_app(_aplicacao(fabrica, relogio, ids).transacao))
    card_ids = _preparar_cards_ativos(cliente_bom)
    app_com_outbox_fora = criar_app(
        _aplicacao(fabrica, relogio, ids, publicador_falha=True).transacao
    )
    cliente_ruim = cliente_local(app_com_outbox_fora, raise_server_exceptions=False)

    resposta = cliente_ruim.post(f"/api/cards/{card_ids[0]}/resposta", json={"nota": "bom"})

    assert resposta.status_code == 500
    assert "outbox" not in resposta.text  # nada interno vaza para quem chama
    sessao_do_dia = cliente_bom.get("/api/sessao").json()
    assert [card["card_id"] for card in sessao_do_dia["novos"]] == card_ids[:2]  # o card segue novo
    with fabrica() as sessao:
        assert sessao.execute(text("select count(*) from pratica.revisao")).scalar_one() == 0
        assert sessao.execute(text("select count(*) from plataforma.outbox")).scalar_one() == 0


def test_a_aplicacao_montada_do_ambiente_funciona_de_ponta_a_ponta(
    banco: Engine, fabrica: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Relógio e ids do sistema, FSRS, banco e configuração: a composição de produção."""
    url = banco.url.render_as_string(hide_password=False)
    monkeypatch.setenv("ESTUDOS_BANCO_URL", url)
    cliente = cliente_local(criar_app_do_ambiente())

    assert cliente.get("/api/saude").json() == {"status": "ok"}
    card_ids = _preparar_cards_ativos(cliente)  # limite padrão de 10 novos: cabem os 3
    sessao: dict[str, Any] = cliente.get("/api/sessao").json()
    assert sorted(card["card_id"] for card in sessao["novos"]) == sorted(card_ids)

    resposta = cliente.post(f"/api/cards/{card_ids[0]}/resposta", json={"nota": "facil"})

    assert resposta.status_code == 200
    depois = cliente.get("/api/sessao").json()
    assert card_ids[0] not in [card["card_id"] for card in depois["novos"]]
