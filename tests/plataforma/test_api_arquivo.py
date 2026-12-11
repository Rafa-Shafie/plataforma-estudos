"""O contrato HTTP do Arquivo (ADR 0045), com fakes no lugar do banco."""

from __future__ import annotations

from tests.plataforma.api_em_memoria import AplicacaoEmMemoria


def test_arquivar_uma_area_tira_da_aba_aprovar_e_trazer_de_volta_devolve() -> None:
    cliente = AplicacaoEmMemoria().cliente()
    corpo = {"nome": "Heap", "area": "Árvores", "cards": [{"frente": "Um?", "verso": "v"}]}
    cliente.post("/api/propostas", json=corpo)

    guardados = cliente.post("/api/arquivo", json={"areas": ["Árvores"]})

    assert guardados.status_code == 200
    assert len(guardados.json()["ids"]) == 1
    assert cliente.get("/api/propostas").json() == []
    assert cliente.get("/api/arquivo").json() == {
        "em_uso": [],
        "arquivadas": [{"area": "Árvores", "cards": 1}],
    }

    de_volta = cliente.post("/api/arquivo/restaurar", json={"areas": ["Árvores"]})

    assert de_volta.json() == guardados.json()
    assert [p["nome"] for p in cliente.get("/api/propostas").json()] == ["Heap"]


def test_sem_area_escolhida_nada_se_arquiva() -> None:
    cliente = AplicacaoEmMemoria().cliente()

    assert cliente.post("/api/arquivo", json={"areas": []}).status_code == 422
