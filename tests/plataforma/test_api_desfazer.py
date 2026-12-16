"""Desfazer a última resposta pela API, sobre fakes (ADR 0032)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

INEXISTENTE = "00000000-0000-0000-0000-00000000ffff"
PROPOSTA = {
    "nome": "Heap",
    "area": "Árvores",
    "cards": [
        {"frente": "O que é um heap?", "verso": "Árvore com a propriedade de heap."},
        {"frente": "Custo de inserir num heap?", "verso": "O(log n)."},
    ],
}


def _responder(cliente: TestClient, card_id: str, nota: str = "bom") -> str:
    resposta = cliente.post(f"/api/cards/{card_id}/resposta", json={"nota": nota})
    assert resposta.status_code == 200
    revisao_id: str = resposta.json()["revisao_id"]
    return revisao_id


def _dois_cards_novos(cliente: TestClient) -> list[str]:
    feito = cliente.post("/api/propostas", json=PROPOSTA).json()
    cliente.post(f"/api/conceitos/{feito['conceito_id']}/aprovar-com-cards")
    return [card["card_id"] for card in cliente.get("/api/sessao").json()["novos"]]


def test_desfazer_devolve_o_card_a_sessao_e_nao_conta_no_progresso() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    primeiro, segundo = _dois_cards_novos(cliente)
    _responder(cliente, primeiro)
    revisao_id = _responder(cliente, segundo)
    assert cliente.get("/api/progresso").json()["volumes"]["hoje"]["respostas"] == 2

    resposta = cliente.post(f"/api/revisoes/{revisao_id}/desfazer")

    assert resposta.status_code == 204
    sessao = cliente.get("/api/sessao").json()
    assert [card["card_id"] for card in sessao["novos"]] == [segundo]
    assert sessao["novos_hoje"] == 1
    assert cliente.get("/api/progresso").json()["volumes"]["hoje"] == {
        "respostas": 1,
        "cards": 1,
        "novos": 1,
    }


def test_so_a_ultima_resposta_se_desfaz() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    primeiro, segundo = _dois_cards_novos(cliente)
    antiga = _responder(cliente, primeiro)
    _responder(cliente, segundo)

    resposta = cliente.post(f"/api/revisoes/{antiga}/desfazer")

    assert resposta.status_code == 409
    assert resposta.json()["erro"] == "resposta_nao_eh_a_ultima"
    assert cliente.get("/api/sessao").json()["novos"] == []


def test_desfazer_a_mesma_duas_vezes_e_recusado() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    [primeiro, _] = _dois_cards_novos(cliente)
    revisao_id = _responder(cliente, primeiro)
    assert cliente.post(f"/api/revisoes/{revisao_id}/desfazer").status_code == 204

    de_novo = cliente.post(f"/api/revisoes/{revisao_id}/desfazer")

    assert de_novo.status_code == 409


def test_revisao_que_nao_existe_volta_404() -> None:
    cliente = AplicacaoEmMemoria().cliente()

    resposta = cliente.post(f"/api/revisoes/{INEXISTENTE}/desfazer")

    assert resposta.status_code == 404
    assert resposta.json()["erro"] == "revisao_nao_encontrada"


def test_card_suspenso_depois_de_responder_nao_se_desfaz() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    [primeiro, _] = _dois_cards_novos(cliente)
    revisao_id = _responder(cliente, primeiro)
    assert cliente.post(f"/api/cards/{primeiro}/suspender").status_code == 204

    resposta = cliente.post(f"/api/revisoes/{revisao_id}/desfazer")

    assert resposta.status_code == 409
    assert resposta.json()["erro"] == "resposta_nao_pode_ser_desfeita"
