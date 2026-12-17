"""O contrato HTTP da tela de aprovação (ADR 0024 e ADR 0025), com fakes no lugar do banco."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

INEXISTENTE = "00000000-0000-0000-0000-00000000ffff"
PROPOSTA = {
    "nome": "Heap",
    "area": "Árvores",
    "cards": [
        {"frente": "O que é um heap?", "verso": "Árvore com a propriedade de heap."},
        {"frente": "Custo de inserir?", "verso": "O(log n)."},
    ],
}


@pytest.fixture
def cliente() -> TestClient:
    return AplicacaoEmMemoria().cliente()


def _propor(cliente: TestClient, proposta: dict[str, Any] = PROPOSTA) -> dict[str, Any]:
    resposta = cliente.post("/api/propostas", json=proposta)
    assert resposta.status_code == 201, resposta.text
    criado: dict[str, Any] = resposta.json()
    return criado


def _erro(resposta: Any, status: int, regra: str) -> None:
    assert resposta.status_code == status, resposta.text
    assert resposta.json()["erro"] == regra


def _situacoes_dos_cards(cliente: TestClient) -> dict[str, str]:
    situacoes: dict[str, str] = {}
    for situacao in ("proposto", "ativo", "descartado"):
        for card in cliente.get("/api/cards", params={"situacao": situacao}).json():
            situacoes[card["id"]] = situacao
    return situacoes


def test_propor_conceito_com_cards_e_ver_na_lista_de_propostas(cliente: TestClient) -> None:
    criado = _propor(cliente)

    propostas = cliente.get("/api/propostas").json()

    assert len(criado["card_ids"]) == 2
    assert propostas == [
        {
            "conceito_id": criado["conceito_id"],
            "nome": "Heap",
            "area": "Árvores",
            "nivel": None,
            "situacao": "proposto",
            "cards": [
                {
                    "id": criado["card_ids"][0],
                    "frente": "O que é um heap?",
                    "verso": "Árvore com a propriedade de heap.",
                    "origem": "manual",
                    "criado_em": "2026-12-02T12:00:00-03:00",
                    "retido_por": None,
                    "aguarda_conferencia": False,
                    "tipo": "pergunta_resposta",
                    "detalhes": {
                        "alternativas": None,
                        "correta": None,
                        "como_funciona": None,
                        "onde_aparece": None,
                    },
                },
                {
                    "id": criado["card_ids"][1],
                    "frente": "Custo de inserir?",
                    "verso": "O(log n).",
                    "origem": "manual",
                    "criado_em": "2026-12-02T12:00:00-03:00",
                    "retido_por": None,
                    "aguarda_conferencia": False,
                    "tipo": "pergunta_resposta",
                    "detalhes": {
                        "alternativas": None,
                        "correta": None,
                        "como_funciona": None,
                        "onde_aparece": None,
                    },
                },
            ],
        }
    ]


def test_o_nivel_entra_na_proposta_e_pode_ser_corrigido(cliente: TestClient) -> None:
    criado = _propor(cliente, {"nome": "Heap", "nivel": "avancado"})
    conceito = f"/api/conceitos/{criado['conceito_id']}"
    [antes] = cliente.get("/api/propostas").json()

    editado = cliente.put(conceito, json={"nome": "Heap", "nivel": "basico"})

    assert editado.status_code == 204
    [depois] = cliente.get("/api/propostas").json()
    assert (antes["nivel"], depois["nivel"]) == ("avancado", "basico")
    _erro(cliente.put(conceito, json={"nome": "Heap", "nivel": "mestre"}), 422, "pedido_invalido")


def test_proposta_pode_vir_sem_cards_e_sem_area(cliente: TestClient) -> None:
    criado = _propor(cliente, {"nome": "Fila"})

    [proposta] = cliente.get("/api/propostas").json()

    assert criado["card_ids"] == []
    assert (proposta["nome"], proposta["area"], proposta["cards"]) == ("Fila", None, [])


def test_proposta_com_card_vazio_nao_cria_nada(cliente: TestClient) -> None:
    proposta = {
        **PROPOSTA,
        "cards": [{"frente": "ok", "verso": "ok"}, {"frente": "", "verso": "v"}],
    }

    _erro(cliente.post("/api/propostas", json=proposta), 422, "conteudo_de_card_invalido")
    _erro(cliente.post("/api/propostas", json={"nome": "  "}), 422, "nome_de_conceito_invalido")

    assert cliente.get("/api/propostas").json() == []


def test_aprovar_tudo_aprova_conceito_e_cards_e_eles_entram_na_revisao(
    cliente: TestClient,
) -> None:
    criado = _propor(cliente)

    resposta = cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar-com-cards")

    assert resposta.status_code == 200
    assert resposta.json() == {"ids": criado["card_ids"]}
    assert cliente.get("/api/propostas").json() == []
    aprovados = cliente.get("/api/conceitos", params={"situacao": "aprovado"}).json()
    assert [c["id"] for c in aprovados] == [criado["conceito_id"]]
    novos = cliente.get("/api/sessao").json()["novos"]
    assert [card["card_id"] for card in novos] == criado["card_ids"]


def test_cards_novos_de_conceito_aprovado_aparecem_e_sao_aprovados(cliente: TestClient) -> None:
    criado = _propor(cliente)
    conceito_id = criado["conceito_id"]
    cliente.post(f"/api/conceitos/{conceito_id}/aprovar-com-cards")
    novo = cliente.post(
        f"/api/conceitos/{conceito_id}/cards",
        json={"cards": [{"frente": "Custo de achar o menor?", "verso": "O(1)."}]},
    ).json()["ids"]

    [proposta] = cliente.get("/api/propostas").json()
    assert proposta["situacao"] == "aprovado"
    assert [card["id"] for card in proposta["cards"]] == novo

    resposta = cliente.post(f"/api/conceitos/{conceito_id}/aprovar-com-cards")
    assert resposta.json() == {"ids": novo}


def test_aprovar_so_o_conceito_deixa_os_cards_esperando(cliente: TestClient) -> None:
    criado = _propor(cliente)

    assert cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar").status_code == 204

    [proposta] = cliente.get("/api/propostas").json()
    assert proposta["situacao"] == "aprovado"
    assert len(proposta["cards"]) == 2


def test_descartar_conceito_leva_junto_os_cards_propostos(cliente: TestClient) -> None:
    criado = _propor(cliente)
    outro = _propor(cliente, {**PROPOSTA, "nome": "Pilha"})

    assert cliente.post(f"/api/conceitos/{criado['conceito_id']}/descartar").status_code == 204

    situacoes = _situacoes_dos_cards(cliente)
    assert [situacoes[i] for i in criado["card_ids"]] == ["descartado", "descartado"]
    assert [situacoes[i] for i in outro["card_ids"]] == ["proposto", "proposto"]
    assert [p["nome"] for p in cliente.get("/api/propostas").json()] == ["Pilha"]


def test_conceito_aprovado_nao_e_descartado_e_os_cards_ficam(cliente: TestClient) -> None:
    criado = _propor(cliente)
    conceito_id = criado["conceito_id"]
    cliente.post(f"/api/conceitos/{conceito_id}/aprovar")

    _erro(
        cliente.post(f"/api/conceitos/{conceito_id}/descartar"),
        409,
        "transicao_de_conceito_invalida",
    )

    situacoes = _situacoes_dos_cards(cliente)
    assert [situacoes[i] for i in criado["card_ids"]] == ["proposto", "proposto"]


def test_editar_conceito_e_card_propostos(cliente: TestClient) -> None:
    criado = _propor(cliente)
    card_id = criado["card_ids"][0]

    conceito = cliente.put(
        f"/api/conceitos/{criado['conceito_id']}", json={"nome": "Min-heap", "area": None}
    )
    card = cliente.put(f"/api/cards/{card_id}", json={"frente": "Nova?", "verso": "Sim."})

    assert (conceito.status_code, card.status_code) == (204, 204)
    [proposta] = cliente.get("/api/propostas").json()
    assert (proposta["nome"], proposta["area"]) == ("Min-heap", None)
    assert (proposta["cards"][0]["frente"], proposta["cards"][0]["verso"]) == ("Nova?", "Sim.")


def test_depois_de_aprovado_nao_se_edita_mais(cliente: TestClient) -> None:
    criado = _propor(cliente)
    cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar-com-cards")

    _erro(
        cliente.put(f"/api/conceitos/{criado['conceito_id']}", json={"nome": "Outro"}),
        409,
        "transicao_de_conceito_invalida",
    )
    _erro(
        cliente.put(f"/api/cards/{criado['card_ids'][0]}", json={"frente": "f", "verso": "v"}),
        409,
        "transicao_de_card_invalida",
    )


def test_edicao_invalida_e_422(cliente: TestClient) -> None:
    criado = _propor(cliente)

    _erro(
        cliente.put(f"/api/conceitos/{criado['conceito_id']}", json={"nome": ""}),
        422,
        "nome_de_conceito_invalido",
    )
    _erro(
        cliente.put(f"/api/cards/{criado['card_ids'][0]}", json={"frente": "f", "verso": " "}),
        422,
        "conteudo_de_card_invalido",
    )


def test_inexistentes_sao_404(cliente: TestClient) -> None:
    _erro(
        cliente.put(f"/api/conceitos/{INEXISTENTE}", json={"nome": "Heap"}),
        404,
        "conceito_nao_encontrado",
    )
    _erro(
        cliente.put(f"/api/cards/{INEXISTENTE}", json={"frente": "f", "verso": "v"}),
        404,
        "card_nao_encontrado",
    )
    _erro(
        cliente.post(f"/api/conceitos/{INEXISTENTE}/aprovar-com-cards"),
        404,
        "conceito_inexistente",
    )


def test_aprovar_tudo_de_conceito_descartado_e_409(cliente: TestClient) -> None:
    criado = _propor(cliente)
    cliente.post(f"/api/conceitos/{criado['conceito_id']}/descartar")

    _erro(
        cliente.post(f"/api/conceitos/{criado['conceito_id']}/aprovar-com-cards"),
        409,
        "conceito_descartado",
    )
