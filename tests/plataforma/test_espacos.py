"""Os espaços pela API, como a PWA os usa (ADR 0064)."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from tests.plataforma.api_em_memoria import AplicacaoEmMemoria


def _espacos(cliente: TestClient) -> list[dict[str, Any]]:
    resposta = cliente.get("/api/espacos")
    assert resposta.status_code == 200
    espacos: list[dict[str, Any]] = resposta.json()
    return espacos


def _aprovado(cliente: TestClient, nome: str, area: str) -> None:
    criado = cliente.post(
        "/api/propostas",
        json={"nome": nome, "area": area, "cards": [{"frente": f"{nome}?", "verso": "sim"}]},
    ).json()
    cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar-com-cards")


def _frentes(cliente: TestClient, espaco_id: str | None = None) -> list[str]:
    parametros = {} if espaco_id is None else {"espaco_id": espaco_id}
    sessao = cliente.get("/api/sessao", params=parametros).json()
    return [card["frente"] for card in sessao["novos"]]


def test_criar_um_espaco_separa_a_revisao_dele() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    _aprovado(cliente, "TCP", "Redes")
    [padrao] = _espacos(cliente)
    assert (padrao["padrao"], padrao["areas"]) == (True, [{"area": "Redes", "conceitos": 1}])

    criado = cliente.post("/api/espacos", json={"nome": "Inglês"})
    assert criado.status_code == 201
    ingles = criado.json()["id"]
    _aprovado(cliente, "Although", "Inglês")

    assert _frentes(cliente) == _frentes(cliente, padrao["id"]) == ["TCP?"]
    assert _frentes(cliente, ingles) == ["Although?"]
    assert cliente.get("/api/espacos/revisao").json() == [
        {"espaco_id": padrao["id"], "meta_de_novos": 10, "para_revisar": 1},
        {"espaco_id": ingles, "meta_de_novos": 5, "para_revisar": 1},
    ]
    assert cliente.get("/api/progresso").json()["meta_de_novos"] == 15


def test_meta_nome_ordem_area_e_saida() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    _aprovado(cliente, "TCP", "Redes")
    padrao = _espacos(cliente)[0]["id"]
    infra = cliente.post("/api/espacos", json={"nome": "Infra"}).json()["id"]

    for metodo, caminho, corpo in (
        ("PUT", f"/api/espacos/{infra}/meta", {"meta": 3}),
        ("PUT", f"/api/espacos/{infra}/nome", {"nome": "Infraestrutura"}),
        ("PUT", "/api/espacos/ordem", {"ids": [infra, padrao]}),
        ("PUT", f"/api/espacos/{infra}/areas", {"area": "Redes"}),
    ):
        assert cliente.request(metodo, caminho, json=corpo).status_code == 204

    primeiro = _espacos(cliente)[0]
    assert (primeiro["nome"], primeiro["areas"]) == (
        "Infraestrutura",
        [{"area": "Redes", "conceitos": 1}],
    )
    assert cliente.get("/api/espacos/revisao").json()[0]["meta_de_novos"] == 3
    assert cliente.post(f"/api/espacos/{infra}/remover").status_code == 409
    cliente.put(f"/api/espacos/{padrao}/areas", json={"area": "Redes"})
    assert cliente.post(f"/api/espacos/{infra}/remover").status_code == 204
    assert len(_espacos(cliente)) == 1


def test_erros_viram_resposta_clara() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    padrao = _espacos(cliente)[0]["id"]
    ninguem = "00000000-0000-0000-0000-000000000999"

    for metodo, caminho, corpo, status in (
        ("POST", "/api/espacos", {"nome": "tecnologia"}, 409),
        ("POST", "/api/espacos", {"nome": " "}, 422),
        ("PUT", f"/api/espacos/{padrao}/meta", {"meta": 101}, 422),
        ("PUT", f"/api/espacos/{ninguem}/meta", {"meta": 1}, 404),
        ("PUT", f"/api/espacos/{ninguem}/nome", {"nome": "X"}, 404),
        ("PUT", f"/api/espacos/{padrao}/areas", {"area": "Culinária"}, 404),
        ("PUT", "/api/espacos/ordem", {"ids": []}, 422),
        ("POST", f"/api/espacos/{padrao}/remover", None, 409),
    ):
        assert cliente.request(metodo, caminho, json=corpo).status_code == status, caminho
    assert cliente.get("/api/sessao", params={"espaco_id": ninguem}).status_code == 404
