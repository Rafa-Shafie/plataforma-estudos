"""O contrato HTTP de suspender e corrigir o que já foi aprovado (ADR 0031), com fakes."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

INEXISTENTE = "00000000-0000-0000-0000-00000000ffff"


@pytest.fixture
def cliente() -> TestClient:
    return AplicacaoEmMemoria().cliente()


def _card_ativo(cliente: TestClient) -> str:
    proposta = {"nome": "Heap", "area": "Árvores", "cards": [{"frente": "Torta?", "verso": "v"}]}
    criado: dict[str, Any] = cliente.post("/api/propostas", json=proposta).json()
    cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar-com-cards")
    card_id: str = criado["card_ids"][0]
    return card_id


def _novos(cliente: TestClient) -> list[str]:
    return [card["card_id"] for card in cliente.get("/api/sessao").json()["novos"]]


def test_suspender_tira_da_sessao_e_aparece_nos_suspensos(cliente: TestClient) -> None:
    card_id = _card_ativo(cliente)

    resposta = cliente.post(f"/api/cards/{card_id}/suspender")

    assert resposta.status_code == 204, resposta.text
    assert _novos(cliente) == []
    [suspenso] = cliente.get("/api/suspensos").json()
    assert suspenso == {
        "card_id": card_id,
        "conceito_id": suspenso["conceito_id"],
        "conceito": "Heap",
        "area": "Árvores",
        "frente": "Torta?",
        "verso": "v",
        "tipo": "pergunta_resposta",
        "detalhes": {
            "alternativas": None,
            "correta": None,
            "como_funciona": None,
            "onde_aparece": None,
        },
    }


def test_corrigir_e_reativar(cliente: TestClient) -> None:
    card_id = _card_ativo(cliente)
    cliente.post(f"/api/cards/{card_id}/suspender")

    corrigido = cliente.put(
        f"/api/cards/{card_id}/correcao", json={"frente": "Certa?", "verso": "Sim."}
    )
    voltou = cliente.post(f"/api/cards/{card_id}/reativar")

    assert (corrigido.status_code, voltou.status_code) == (204, 204)
    assert cliente.get("/api/suspensos").json() == []
    [card] = cliente.get("/api/sessao").json()["novos"]
    assert (card["card_id"], card["frente"], card["verso"]) == (card_id, "Certa?", "Sim.")


@pytest.mark.parametrize(
    ("metodo", "caminho", "corpo"),
    [
        ("post", "suspender", None),
        ("post", "reativar", None),
        ("put", "correcao", {"frente": "a?", "verso": "b"}),
    ],
)
def test_card_inexistente(
    cliente: TestClient, metodo: str, caminho: str, corpo: dict[str, str] | None
) -> None:
    resposta = cliente.request(metodo, f"/api/cards/{INEXISTENTE}/{caminho}", json=corpo)

    assert resposta.status_code == 404, resposta.text
    assert resposta.json()["erro"] == "card_nao_encontrado"


def test_proposta_nao_se_suspende(cliente: TestClient) -> None:
    proposta = {"nome": "Fila", "cards": [{"frente": "f?", "verso": "v"}]}
    card_id = cliente.post("/api/propostas", json=proposta).json()["card_ids"][0]

    resposta = cliente.post(f"/api/cards/{card_id}/suspender")

    assert resposta.status_code == 409, resposta.text
    assert resposta.json()["erro"] == "transicao_de_card_invalida"
