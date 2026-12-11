"""O contrato HTTP da aprovação automática (ADR 0042), com fakes no lugar do banco."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from estudos.pratica.contratos.card import CardProposto, OrigemDoCard
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria


@pytest.fixture
def aplicacao() -> AplicacaoEmMemoria:
    return AplicacaoEmMemoria()


def _propor_como_assistente(aplicacao: AplicacaoEmMemoria, conceito_id: str, *frentes: str) -> None:
    aplicacao.casos.propor_cards_sem_repetir().executar(
        conceito_id=aplicacao.casos.consultar_conceitos()
        .executar(termo="")
        .conceitos[0]
        .conceito_id,
        cards=[CardProposto(frente=f, verso="v") for f in frentes],
        origem=OrigemDoCard.ASSISTENTE,
    )


def _proposta(cliente: TestClient) -> dict[str, Any]:
    corpo = {"nome": "Heap", "area": "Árvores", "cards": [{"frente": "Um?", "verso": "v"}]}
    criado: dict[str, Any] = cliente.post("/api/propostas", json=corpo).json()
    return criado


def test_nasce_desligada_e_liga_pela_pwa(aplicacao: AplicacaoEmMemoria) -> None:
    cliente = aplicacao.cliente()
    antes = cliente.get("/api/automacao").json()

    resposta = cliente.put("/api/automacao", json={"ligada": True})

    assert antes == {
        "ligada": False,
        "mudada_em": None,
        "entraram": [],
        "lote": None,
        "conferencia": False,
        "esperando_conferencia": 0,
    }
    assert resposta.status_code == 204, resposta.text
    assert cliente.get("/api/automacao").json()["ligada"] is True


def test_o_que_entrou_e_o_que_ficou_aparecem(aplicacao: AplicacaoEmMemoria) -> None:
    cliente = aplicacao.cliente()
    criado = _proposta(cliente)
    cliente.put("/api/automacao", json={"ligada": True})

    _propor_como_assistente(aplicacao, criado["conceito_id"], "Custo de inserir?", "um?  ")

    [entrada] = cliente.get("/api/automacao").json()["entraram"]
    assert (entrada["conceito"], entrada["frente"]) == ("Heap", "Custo de inserir?")
    [proposta] = cliente.get("/api/propostas").json()
    # O card criado à mão continua esperando, sem motivo: a política não decide sobre ele.
    assert [card["retido_por"] for card in proposta["cards"]] == [None]


def test_aprovar_tudo_e_desfazer(aplicacao: AplicacaoEmMemoria) -> None:
    cliente = aplicacao.cliente()
    criado = _proposta(cliente)
    pedido = {"conceito_ids": [criado["conceito_id"]], "card_ids": criado["card_ids"]}

    aprovados = cliente.post("/api/propostas/aprovar-tudo", json=pedido)
    lote = cliente.get("/api/automacao").json()["lote"]
    desfeitos = cliente.post("/api/propostas/desfazer-lote")

    assert aprovados.json() == {"ids": criado["card_ids"]}
    assert lote["nao_vistos"] == 1
    assert desfeitos.json() == {"ids": criado["card_ids"]}
    [proposta] = cliente.get("/api/propostas").json()
    assert [card["id"] for card in proposta["cards"]] == criado["card_ids"]
