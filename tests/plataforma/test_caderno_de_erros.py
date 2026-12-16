"""O caderno de erros pelas duas portas: o MCP registra, a PWA confirma (ADR 0054)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

import anyio
from fastapi.testclient import TestClient
from mcp import Client

from estudos.plataforma.servidor_mcp import INSTRUCOES, criar_servidor_mcp
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

REGISTRAR = "registrar_tentativa"
CONSULTAR = "consultar_tentativas"
ROTA = "/api/tentativas"


def _com_cliente[T](aplicacao: AplicacaoEmMemoria, usar: Callable[[Client], Awaitable[T]]) -> T:
    async def rodar() -> T:
        async with Client(criar_servidor_mcp(aplicacao.transacao)) as cliente:
            return await usar(cliente)

    return anyio.run(rodar)


def _chamar(aplicacao: AplicacaoEmMemoria, ferramenta: str, **argumentos: Any) -> dict[str, Any]:
    resultado = _com_cliente(aplicacao, lambda c: c.call_tool(ferramenta, argumentos))
    assert not resultado.is_error, resultado.content
    assert resultado.structured_content is not None
    return dict(resultado.structured_content)


def _conceito(api: TestClient, nome: str) -> str:
    conceito_id = str(api.post("/api/conceitos", json={"nome": nome}).json()["id"])
    assert api.post(f"/api/conceitos/{conceito_id}/aprovar").status_code == 204
    return conceito_id


def _lista(conceitos: list[str], **mudancas: Any) -> dict[str, Any]:
    return {
        "fonte": "lista",
        "atividade": "Lista 2 de redes",
        "questoes": [
            {"questao": n, "conceito_id": c, "acertou": False, "tipo_de_erro": "confusao"}
            for n, c in enumerate(conceitos, start=1)
        ],
        **mudancas,
    }


def test_registra_pelo_mcp_confirma_na_pwa_e_o_padrao_aparece() -> None:
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()
    conceitos = [_conceito(api, nome) for nome in ("TCP", "UDP", "DNS")]

    anotadas = _chamar(aplicacao, REGISTRAR, **_lista(conceitos))["anotacoes"]

    assert [a["desfecho"] for a in anotadas] == ["criada"] * 3
    assert api.get("/api/erros").json()["questoes"] == 0

    ids = [a["tentativa"]["tentativa_id"] for a in anotadas]
    assert api.post(f"{ROTA}/confirmar", json={"tentativa_ids": ids}).status_code == 204

    caderno = api.get("/api/erros").json()
    assert (caderno["questoes"], caderno["erros"]) == (3, 3)
    assert caderno["tipos"] == [{"tipo": "confusao", "erros": 3}]
    assert caderno["padroes"] == [
        {"tipo": "confusao", "conceitos": ["DNS", "TCP", "UDP"], "erros": 3}
    ]
    assert [c["nome"] for c in caderno["conceitos"]] == ["DNS", "TCP", "UDP"]

    assert api.post(f"{ROTA}/{ids[0]}/descartar").status_code == 204
    depois = api.get("/api/erros").json()
    assert (depois["questoes"], depois["padroes"]) == (2, [])

    assert api.post(f"{ROTA}/{ids[0]}/restaurar").status_code == 204
    assert api.post(f"{ROTA}/confirmar", json={"tentativa_ids": ids[:1]}).status_code == 204
    assert api.get("/api/erros").json()["questoes"] == 3
    assert api.get("/api/erros").json()["questoes"] == 3


def test_o_assistente_consulta_o_que_espera_e_o_que_foi_recusado() -> None:
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()
    conceito = _conceito(api, "TCP")
    anotadas = _chamar(aplicacao, REGISTRAR, **_lista([conceito, conceito]))["anotacoes"]
    assert (
        api.post(f"{ROTA}/{anotadas[1]['tentativa']['tentativa_id']}/descartar").status_code == 204
    )

    caderno = _chamar(aplicacao, CONSULTAR)

    assert [t["questao"] for t in caderno["esperando_confirmacao"]] == [1]
    assert caderno["confirmadas"] == []
    assert [t["questao"] for t in caderno["descartadas"]] == [2]


def test_o_assistente_nao_confirma_nem_manda_enunciado() -> None:
    assert REGISTRAR in INSTRUCOES
    ferramentas = _com_cliente(AplicacaoEmMemoria(), lambda c: c.list_tools()).tools
    por_nome = {f.name: f for f in ferramentas}
    assert "NUNCA inclua o enunciado" in (por_nome[REGISTRAR].description or "")
    assert not {"confirmar_tentativas", "descartar_tentativa"} & set(por_nome)
    campos = por_nome[REGISTRAR].input_schema["$defs"]["QuestaoIn"]["properties"]
    assert set(campos) == {"questao", "conceito_id", "acertou", "tipo_de_erro", "confianca"}


def test_pela_pwa_ele_corrige_antes_de_confirmar() -> None:
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()
    certo = _conceito(api, "TCP")
    proposto = str(api.post("/api/conceitos", json={"nome": "UDP"}).json()["id"])
    [anotada] = _chamar(aplicacao, REGISTRAR, **_lista([proposto]))["anotacoes"]
    tentativa_id = anotada["tentativa"]["tentativa_id"]
    confirmar = {"tentativa_ids": [tentativa_id]}

    assert anotada["tentativa"]["conceito_aprovado"] is False
    assert api.post(f"{ROTA}/confirmar", json=confirmar).status_code == 409

    correcao = {"conceito_id": certo, "acertou": True, "tipo_de_erro": None}
    assert api.put(f"{ROTA}/{tentativa_id}", json=correcao).status_code == 204
    assert api.post(f"{ROTA}/confirmar", json=confirmar).status_code == 204

    [relida] = api.get(ROTA).json()
    assert (relida["conceito"], relida["acertou"], relida["situacao"]) == (
        "TCP",
        True,
        "confirmada",
    )


def test_erros_chegam_com_o_status_certo() -> None:
    api = AplicacaoEmMemoria().cliente()
    nada = str(UUID(int=900))

    assert api.post(f"{ROTA}/{nada}/descartar").status_code == 404
    assert api.post(f"{ROTA}/confirmar", json={"tentativa_ids": [nada]}).status_code == 404
    assert api.post(f"{ROTA}/confirmar", json={"tentativa_ids": []}).status_code == 422
    assert api.get(ROTA).json() == []


def test_conceito_que_ainda_nao_existe_entra_sem_cards_e_espera_aprovacao() -> None:
    # O caminho que a descrição de `registrar_tentativa` manda o assistente seguir.
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()

    despejo = _chamar(
        aplicacao,
        "registrar_despejo",
        texto="Errei na lista uma questão sobre ARP.",
        conceitos_novos=[{"nome": "ARP", "area": "Redes"}],
    )
    [conceito_id] = despejo["conceitos_criados"]
    [anotada] = _chamar(aplicacao, REGISTRAR, **_lista([conceito_id]))["anotacoes"]
    confirmar = {"tentativa_ids": [anotada["tentativa"]["tentativa_id"]]}

    assert [p["nome"] for p in api.get("/api/propostas").json()] == ["ARP"]
    assert api.post(f"/api/conceitos/{conceito_id}/aprovar").status_code == 204
    assert api.post(f"{ROTA}/confirmar", json=confirmar).status_code == 204
