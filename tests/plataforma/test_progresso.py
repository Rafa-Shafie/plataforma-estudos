"""A rota do Progresso, sobre fakes: responder card e ver o que aparece (ADR 0049)."""

from __future__ import annotations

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
