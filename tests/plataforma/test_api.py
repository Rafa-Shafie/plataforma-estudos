"""O contrato HTTP da API da F1 (ADR 0023), com fakes no lugar do banco."""

from __future__ import annotations

from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

INEXISTENTE = "00000000-0000-0000-0000-00000000ffff"
CARDS = {
    "cards": [
        {"frente": "O que é um heap?", "verso": "Árvore com a propriedade de heap."},
        {"frente": "Custo de inserir num heap?", "verso": "O(log n)."},
    ]
}


@pytest.fixture
def aplicacao() -> AplicacaoEmMemoria:
    return AplicacaoEmMemoria()


@pytest.fixture
def cliente(aplicacao: AplicacaoEmMemoria) -> TestClient:
    return aplicacao.cliente()


def _conceito(cliente: TestClient, nome: str = "Heap", *, aprovado: bool = True) -> str:
    resposta = cliente.post("/api/conceitos", json={"nome": nome, "area": "Árvores"})
    assert resposta.status_code == 201
    conceito_id: str = resposta.json()["id"]
    if aprovado:
        assert cliente.post(f"/api/conceitos/{conceito_id}/aprovar").status_code == 204
    return conceito_id


def _cards_ativos(cliente: TestClient, conceito_id: str) -> list[str]:
    resposta = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS)
    assert resposta.status_code == 201
    ids: list[str] = resposta.json()["ids"]
    for card_id in ids:
        assert cliente.post(f"/api/cards/{card_id}/aprovar").status_code == 204
    return ids


def _erro(resposta: Any, status: int, regra: str) -> None:
    assert resposta.status_code == status, resposta.text
    corpo = resposta.json()
    assert corpo["erro"] == regra
    assert corpo["mensagem"]


def test_saude(cliente: TestClient) -> None:
    resposta = cliente.get("/api/saude")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_o_total_de_cards_ativos_por_conceito(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    ids = _cards_ativos(cliente, conceito_id)

    assert cliente.get("/api/cards-por-conceito").json() == [
        {"conceito_id": conceito_id, "total": len(ids)}
    ]


def test_tirar_um_conceito_da_revisao_e_trazer_de_volta(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    ids = _cards_ativos(cliente, conceito_id)

    tirados = cliente.post(f"/api/conceitos/{conceito_id}/suspender").json()["ids"]
    assert sorted(tirados) == sorted(ids)
    assert cliente.get("/api/sessao").json()["novos"] == []

    cliente.post(f"/api/conceitos/{conceito_id}/reativar")
    assert len(cliente.get("/api/sessao").json()["novos"]) == len(ids)


def test_por_e_tirar_uma_area_do_foco(cliente: TestClient) -> None:
    cliente.post("/api/conceitos", json={"nome": "TCP", "area": "Redes"})

    assert cliente.put("/api/foco", json={"area": "Redes", "em_foco": True}).status_code == 204
    assert cliente.get("/api/foco").json() == {"areas": ["Redes"], "cursos": []}

    cliente.put("/api/foco", json={"area": "Redes", "em_foco": False})
    assert cliente.get("/api/foco").json() == {"areas": [], "cursos": []}

    _erro(
        cliente.put("/api/foco", json={"area": "Culinária", "em_foco": True}),
        404,
        "area_inexistente",
    )


def test_cadastrar_um_curso_com_modulo_e_remover(cliente: TestClient) -> None:
    pedido = {"nome": "Redes", "origem": "autoral", "nivel_alvo": "avancado"}
    curso_id = cliente.post("/api/cursos", json=pedido).json()["id"]
    cliente.post(f"/api/cursos/{curso_id}/modulos", json={"nome": "Transporte"})

    [curso] = cliente.get("/api/cursos").json()
    assert curso["nivel_alvo"] == "avancado"
    assert [m["nome"] for m in curso["modulos"]] == ["Transporte"]
    _erro(cliente.post("/api/cursos", json=pedido), 409, "curso_repetido")

    cliente.post(f"/api/cursos/{curso_id}/remover")
    assert cliente.get("/api/cursos").json()[0]["removido"]


# --- o caminho feliz: do conceito proposto à revisão ---------------------------------------------


def test_do_conceito_proposto_ate_responder_o_card(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente, aprovado=False)

    propostos = cliente.get("/api/conceitos", params={"situacao": "proposto"}).json()
    assert propostos == [
        {
            "id": conceito_id,
            "nome": "Heap",
            "area": "Árvores",
            "situacao": "proposto",
            "nivel": None,
        }
    ]

    cliente.post(f"/api/conceitos/{conceito_id}/aprovar")
    ids = _cards_ativos(cliente, conceito_id)

    sessao = cliente.get("/api/sessao").json()
    assert sessao["dia_de_estudo"] == "2026-12-02"
    assert sessao["vencidos"] == []
    assert [card["card_id"] for card in sessao["novos"]] == ids
    assert sessao["novos"][0] == {
        "card_id": ids[0],
        "conceito_id": conceito_id,
        "frente": "O que é um heap?",
        "verso": "Árvore com a propriedade de heap.",
        "e_novo": True,
        "conceito": "Heap",
        "atencao": [],
        "tipo": "pergunta_resposta",
        "detalhes": {
            "alternativas": None,
            "correta": None,
            "como_funciona": None,
            "onde_aparece": None,
        },
        # o agendador de teste, em segundos: 10 min, 1 dia, 3 dias e 7 dias
        "previa": {"errei": 600, "dificil": 86_400, "bom": 259_200, "facil": 604_800},
    }

    resposta = cliente.post(f"/api/cards/{ids[0]}/resposta", json={"nota": "bom"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["vence_em"] == "2026-12-05T12:00:00-03:00"  # o agendador de teste
    assert set(corpo) == {"revisao_id", "vence_em"}
    depois = cliente.get("/api/sessao").json()
    assert [card["card_id"] for card in depois["novos"]] == [ids[1]]
    assert depois["vencidos"] == []


def test_card_errado_aparece_como_aguardando_com_a_hora_em_que_volta(
    cliente: TestClient,
) -> None:
    [card_id, outro] = _cards_ativos(cliente, _conceito(cliente))
    cliente.post(f"/api/cards/{card_id}/resposta", json={"nota": "errei"})  # volta em 10 min
    cliente.post(f"/api/cards/{outro}/resposta", json={"nota": "bom"})  # volta em 3 dias

    sessao = cliente.get("/api/sessao").json()

    assert sessao["vencidos"] == []
    assert sessao["novos"] == []
    assert sessao["aguardando"] == 1
    assert sessao["proximo_vencimento"] == "2026-12-02T12:10:00-03:00"


def test_sem_cards_aguardando_o_proximo_vencimento_e_nulo(cliente: TestClient) -> None:
    sessao = cliente.get("/api/sessao").json()

    assert sessao["aguardando"] == 0
    assert sessao["proximo_vencimento"] is None


def test_cards_criados_pela_api_nascem_propostos_com_origem_manual(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    ids = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]

    propostos = cliente.get("/api/cards", params={"situacao": "proposto"}).json()

    assert [card["id"] for card in propostos] == ids
    assert propostos[0]["origem"] == "manual"
    assert propostos[0]["situacao"] == "proposto"
    assert propostos[0]["conceito_id"] == conceito_id
    assert propostos[0]["frente"] == "O que é um heap?"
    # Ainda não entra na revisão: falta o aprovar.
    assert cliente.get("/api/sessao").json()["novos"] == []


def test_aprovar_card_move_da_lista_de_propostos_para_a_de_ativos(cliente: TestClient) -> None:
    ids = _cards_ativos(cliente, _conceito(cliente))

    assert cliente.get("/api/cards", params={"situacao": "proposto"}).json() == []
    ativos = cliente.get("/api/cards", params={"situacao": "ativo"}).json()
    assert [card["id"] for card in ativos] == ids


def test_descartar_card_proposto(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    [card_id, _] = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]

    assert cliente.post(f"/api/cards/{card_id}/descartar").status_code == 204

    descartados = cliente.get("/api/cards", params={"situacao": "descartado"}).json()
    assert [card["id"] for card in descartados] == [card_id]


def test_descartar_conceito_proposto(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente, aprovado=False)

    assert cliente.post(f"/api/conceitos/{conceito_id}/descartar").status_code == 204

    descartados = cliente.get("/api/conceitos", params={"situacao": "descartado"}).json()
    assert [conceito["id"] for conceito in descartados] == [conceito_id]


def test_a_meta_de_novos_vale_na_sessao() -> None:
    aplicacao = AplicacaoEmMemoria(meta_de_novos=1)
    cliente = aplicacao.cliente()
    ids = _cards_ativos(cliente, _conceito(cliente))

    sessao = cliente.get("/api/sessao").json()

    assert [card["card_id"] for card in sessao["novos"]] == ids[:1]


def test_responder_publica_o_evento_da_revisao(
    aplicacao: AplicacaoEmMemoria, cliente: TestClient
) -> None:
    [card_id, _] = _cards_ativos(cliente, _conceito(cliente))

    cliente.post(f"/api/cards/{card_id}/resposta", json={"nota": "errei"})

    [evento] = aplicacao.publicador.eventos
    assert type(evento).__name__ == "RevisaoRegistrada"


def test_a_confianca_marcada_antes_de_revelar_vai_no_evento(
    aplicacao: AplicacaoEmMemoria, cliente: TestClient
) -> None:
    [card_id, _] = _cards_ativos(cliente, _conceito(cliente))

    resposta = cliente.post(
        f"/api/cards/{card_id}/resposta", json={"nota": "errei", "confianca": "certeza"}
    )

    assert resposta.status_code == 200
    [evento] = aplicacao.publicador.eventos
    assert isinstance(evento, RevisaoRegistrada)
    assert evento.confianca is Confianca.CERTEZA


def test_pular_a_confianca_deixa_o_evento_sem_ela(
    aplicacao: AplicacaoEmMemoria, cliente: TestClient
) -> None:
    [card_id, _] = _cards_ativos(cliente, _conceito(cliente))

    cliente.post(f"/api/cards/{card_id}/resposta", json={"nota": "bom"})

    [evento] = aplicacao.publicador.eventos
    assert isinstance(evento, RevisaoRegistrada)
    assert evento.confianca is None


def test_confianca_fora_dos_quatro_graus_e_422(
    aplicacao: AplicacaoEmMemoria, cliente: TestClient
) -> None:
    [card_id, _] = _cards_ativos(cliente, _conceito(cliente))

    resposta = cliente.post(
        f"/api/cards/{card_id}/resposta", json={"nota": "bom", "confianca": "acho"}
    )

    assert resposta.status_code == 422
    assert aplicacao.publicador.eventos == []


# --- erros: o corpo é sempre {"erro", "mensagem"} ------------------------------------------------


def test_card_inexistente_e_404(cliente: TestClient) -> None:
    for caminho in ("resposta", "aprovar", "descartar"):
        corpo = {"nota": "bom"} if caminho == "resposta" else None
        resposta = cliente.post(f"/api/cards/{INEXISTENTE}/{caminho}", json=corpo)
        _erro(resposta, 404, "card_nao_encontrado")


def test_conceito_inexistente_e_404(cliente: TestClient) -> None:
    _erro(cliente.post(f"/api/conceitos/{INEXISTENTE}/aprovar"), 404, "conceito_nao_encontrado")
    _erro(cliente.post(f"/api/conceitos/{INEXISTENTE}/descartar"), 404, "conceito_nao_encontrado")
    _erro(
        cliente.post(f"/api/conceitos/{INEXISTENTE}/cards", json=CARDS),
        404,
        "conceito_inexistente",
    )


def test_aprovar_card_com_conceito_nao_aprovado_e_409(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente, aprovado=False)
    [card_id, _] = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]

    _erro(cliente.post(f"/api/cards/{card_id}/aprovar"), 409, "conceito_nao_aprovado")


def test_conceito_descartado_nao_aceita_cards(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente, aprovado=False)
    cliente.post(f"/api/conceitos/{conceito_id}/descartar")

    resposta = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS)

    _erro(resposta, 409, "conceito_descartado")


def test_conceito_aprovado_nao_pode_ser_descartado(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)

    _erro(
        cliente.post(f"/api/conceitos/{conceito_id}/descartar"),
        409,
        "transicao_de_conceito_invalida",
    )


def test_card_ativo_nao_pode_ser_aprovado_nem_descartado_de_novo(cliente: TestClient) -> None:
    [card_id, _] = _cards_ativos(cliente, _conceito(cliente))

    _erro(cliente.post(f"/api/cards/{card_id}/aprovar"), 409, "transicao_de_card_invalida")
    _erro(cliente.post(f"/api/cards/{card_id}/descartar"), 409, "transicao_de_card_invalida")


def test_responder_card_que_nao_esta_ativo_e_409(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    [card_id, _] = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]

    resposta = cliente.post(f"/api/cards/{card_id}/resposta", json={"nota": "bom"})

    _erro(resposta, 409, "card_nao_esta_ativo")


def test_nome_de_conceito_vazio_e_422(cliente: TestClient) -> None:
    _erro(cliente.post("/api/conceitos", json={"nome": "   "}), 422, "nome_de_conceito_invalido")


def test_frente_de_card_vazia_e_422(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    corpo = {"cards": [{"frente": " ", "verso": "resposta"}]}

    resposta = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=corpo)

    _erro(resposta, 422, "conteudo_de_card_invalido")


def test_card_invalido_no_meio_nao_deixa_os_outros_pela_metade(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    corpo = {"cards": [{"frente": "ok?", "verso": "ok"}, {"frente": "", "verso": "x"}]}

    cliente.post(f"/api/conceitos/{conceito_id}/cards", json=corpo)

    assert cliente.get("/api/cards", params={"situacao": "proposto"}).json() == []


@pytest.mark.parametrize(
    ("metodo", "caminho", "corpo"),
    [
        ("post", f"/api/cards/{INEXISTENTE}/resposta", {"nota": "otimo"}),  # nota que não existe
        ("post", f"/api/cards/{INEXISTENTE}/resposta", {}),  # sem nota
        ("post", "/api/cards/nao-e-um-uuid/aprovar", None),
        ("post", "/api/conceitos", {"area": "Árvores"}),  # sem nome
        ("post", f"/api/conceitos/{INEXISTENTE}/cards", {"cards": []}),  # nada para propor
        ("get", "/api/cards", None),  # a situação é obrigatória
        ("get", "/api/conceitos?situacao=qualquer", None),
    ],
)
def test_pedido_malformado_e_422_no_formato_de_erro(
    cliente: TestClient, metodo: str, caminho: str, corpo: dict[str, Any] | None
) -> None:
    resposta = cliente.request(metodo, caminho, json=corpo)

    _erro(resposta, 422, "pedido_invalido")


def test_erro_do_pedido_nao_ecoa_o_que_foi_enviado(cliente: TestClient) -> None:
    resposta = cliente.post("/api/conceitos", json={"nome": 123456789, "area": "Árvores"})

    assert resposta.status_code == 422
    assert "123456789" not in resposta.text


def test_os_ids_devolvidos_sao_uuids(cliente: TestClient) -> None:
    conceito_id = _conceito(cliente)
    ids = cliente.post(f"/api/conceitos/{conceito_id}/cards", json=CARDS).json()["ids"]

    assert all(isinstance(UUID(valor), UUID) for valor in [conceito_id, *ids])


def test_cumprida_a_meta_a_sessao_so_traz_mais_novos_se_pedir() -> None:
    aplicacao = AplicacaoEmMemoria(meta_de_novos=0)
    cliente = aplicacao.cliente()
    ids = _cards_ativos(cliente, _conceito(cliente))

    normal = cliente.get("/api/sessao").json()
    continuando = cliente.get("/api/sessao", params={"continuar": "true"}).json()

    assert normal["novos"] == []
    assert (normal["novos_hoje"], normal["meta_de_novos"], normal["ha_mais_novos"]) == (0, 0, True)
    assert [card["card_id"] for card in continuando["novos"]] == ids[:1]
    assert continuando["ha_mais_novos"] is True


def test_lista_os_cards_de_um_conceito_com_o_novo_esperando_aprovacao(
    cliente: TestClient,
) -> None:
    conceito_id = _conceito(cliente)
    ativos = _cards_ativos(cliente, conceito_id)
    [novo] = cliente.post(
        f"/api/conceitos/{conceito_id}/cards",
        json={"cards": [{"frente": "Card escrito por mim?", "verso": "Sim."}]},
    ).json()["ids"]

    lista = cliente.get(f"/api/conceitos/{conceito_id}/cards").json()

    assert [card["id"] for card in lista["cards"]] == [*ativos, novo]
    assert lista["cards"][-1]["situacao"] == "proposto"
    assert (lista["suspensos"], lista["arquivados"]) == (0, 0)


def test_cards_de_conceito_que_nao_existe_e_404(cliente: TestClient) -> None:
    resposta = cliente.get("/api/conceitos/00000000-0000-0000-0000-000000000000/cards")

    _erro(resposta, 404, "conceito_inexistente")


def test_ligar_conceito_ao_modulo_e_focar_o_curso(cliente: TestClient) -> None:
    curso_id = cliente.post("/api/cursos", json={"nome": "Redes", "origem": "autoral"}).json()["id"]
    modulos = f"/api/cursos/{curso_id}/modulos"
    modulo_id = cliente.post(modulos, json={"nome": "Transporte"}).json()["id"]
    inexistente = {"conceito_ids": ["00000000-0000-0000-0000-000000000999"]}
    _erro(
        cliente.put(f"{modulos}/{modulo_id}/conceitos", json=inexistente),
        422,
        "conceito_indisponivel",
    )

    foco = {"curso_id": curso_id, "em_foco": True}
    assert cliente.put("/api/foco/curso", json=foco).status_code == 204
    assert cliente.get("/api/foco").json() == {"areas": [], "cursos": [curso_id]}
