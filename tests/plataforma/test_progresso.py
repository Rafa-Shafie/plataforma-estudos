"""A rota do Progresso, sobre fakes: responder card e ver o que aparece (ADR 0049)."""

from __future__ import annotations

from datetime import UTC, datetime

from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

PROPOSTA = {
    "nome": "Heap",
    "area": "Árvores",
    "cards": [{"frente": "O que é um heap?", "verso": "Árvore com a propriedade de heap."}],
}


def test_o_que_foi_respondido_aparece_no_progresso_sem_o_verso() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    feito = cliente.post("/api/propostas", json=PROPOSTA).json()
    cliente.post(f"/api/conceitos/{feito['conceito_id']}/aprovar-com-cards")
    [card] = cliente.get("/api/sessao").json()["novos"]
    cliente.post(
        f"/api/cards/{card['card_id']}/resposta", json={"nota": "errei", "confianca": "certeza"}
    )

    resposta = cliente.get("/api/progresso", params={"recorte": "semana"})

    assert resposta.status_code == 200
    progresso = resposta.json()
    assert progresso["volumes"]["hoje"] == {"respostas": 1, "cards": 1, "novos": 1}
    assert progresso["meta_de_novos"] == 10
    assert progresso["notas"] == {"errei": 1, "dificil": 0, "bom": 0, "facil": 0}
    assert progresso["geral"] == {
        "acertos": 0,
        "respostas": 1,
        "percentual": 0,
        "faixa": "dados_insuficientes",
    }
    [engano] = progresso["achava_que_sabia"]["itens"]
    assert (engano["frente"], engano["conceito"]) == ("O que é um heap?", "Heap")
    assert "propriedade de heap" not in resposta.text


def test_recorte_padrao_e_o_mes_e_um_desconhecido_e_recusado() -> None:
    cliente = AplicacaoEmMemoria().cliente()

    assert cliente.get("/api/progresso").json()["recorte"] == "mes"
    assert cliente.get("/api/progresso", params={"recorte": "decada"}).status_code == 422


def test_a_retrospectiva_so_aparece_na_epoca_e_traz_o_ano() -> None:
    aplicacao = AplicacaoEmMemoria()
    cliente = aplicacao.cliente()
    feito = cliente.post("/api/propostas", json=PROPOSTA).json()
    cliente.post(f"/api/conceitos/{feito['conceito_id']}/aprovar-com-cards")
    [card] = cliente.get("/api/sessao").json()["novos"]
    cliente.post(f"/api/cards/{card['card_id']}/resposta", json={"nota": "bom"})

    assert cliente.get("/api/progresso").json()["retrospectiva_do_ano"] is None
    fora = cliente.get("/api/retrospectiva").json()
    assert (fora["ano"], fora["em_epoca"]) == (2026, False)

    aplicacao.relogio.definir(datetime(2026, 12, 20, 12, tzinfo=UTC))
    assert cliente.get("/api/progresso").json()["retrospectiva_do_ano"] == 2026
    retro = cliente.get("/api/retrospectiva").json()
    assert retro["em_epoca"] is True
    assert retro["volume"] == {"respostas": 1, "cards": 1, "novos": 1}
    assert [m["respostas"] for m in retro["meses"]][11] == 1
    assert len(retro["meses"]) == 12
    assert (
        cliente.get("/api/retrospectiva", params={"ano": 2025}).json()["volume"]["respostas"] == 0
    )
    assert cliente.get("/api/retrospectiva", params={"ano": "x"}).status_code == 422
