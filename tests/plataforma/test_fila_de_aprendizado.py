"""A fila de aprendizado pelas duas portas: o MCP do assistente e a REST da PWA (ADR 0047)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

import anyio
from mcp import Client

from estudos.plataforma.servidor_mcp import INSTRUCOES, criar_servidor_mcp
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

REGISTRAR = "registrar_na_fila_de_aprendizado"
CONSULTAR = "consultar_fila_de_aprendizado"
ROTA = "/api/fila-de-aprendizado"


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


def _item(nome: str = "Idempotência", **mudancas: Any) -> dict[str, Any]:
    return {
        "nome": nome,
        "area": "Sistemas Distribuídos",
        "prioridade": "media",
        "origem": "projeto",
        "origem_detalhe": "automações",
        "contexto": "O webhook pode chegar duas vezes.",
        **mudancas,
    }


def test_o_assistente_registra_e_nada_vira_conceito_nem_card() -> None:
    aplicacao = AplicacaoEmMemoria()

    resposta = _chamar(aplicacao, REGISTRAR, itens=[_item(prioridade="alta")])

    [registro] = resposta["registros"]
    assert registro["desfecho"] == "criado"
    assert registro["item"]["nome"] == "Idempotência"
    assert registro["item"]["andamento"] == "pendente"
    assert registro["item"]["conceito_id"] is None
    assert _chamar(aplicacao, "consultar_conceitos")["conceitos"] == []
    assert _chamar(aplicacao, "listar_propostas")["propostas"] == []


def test_o_assistente_consulta_a_fila_com_filtros() -> None:
    aplicacao = AplicacaoEmMemoria()
    _chamar(
        aplicacao,
        REGISTRAR,
        itens=[_item("Webhooks", prioridade="baixa"), _item("Métodos HTTP", prioridade="alta")],
    )

    tudo = _chamar(aplicacao, CONSULTAR)
    altas = _chamar(aplicacao, CONSULTAR, prioridade="alta")
    pelo_nome = _chamar(aplicacao, CONSULTAR, termo="webhook", andamento="pendente")

    assert [i["nome"] for i in tudo["itens"]] == ["Métodos HTTP", "Webhooks"]
    assert tudo["ficaram_de_fora"] == 0
    assert [i["nome"] for i in altas["itens"]] == ["Métodos HTTP"]
    assert [i["nome"] for i in pelo_nome["itens"]] == ["Webhooks"]


def test_repetido_e_parecido_chegam_explicados_ao_assistente() -> None:
    aplicacao = AplicacaoEmMemoria()
    _chamar(aplicacao, REGISTRAR, itens=[_item()])

    resposta = _chamar(
        aplicacao,
        REGISTRAR,
        itens=[_item("idempotencia"), _item("Idempotência em APIs")],
    )

    igual, parecido = resposta["registros"]
    assert igual["desfecho"] == "ja_na_fila"
    assert (parecido["desfecho"], parecido["nome"]) == ("parecido", "Idempotência em APIs")
    assert parecido["item"]["nome"] == "Idempotência"
    assert len(_chamar(aplicacao, CONSULTAR)["itens"]) == 1


def test_dado_pessoal_vira_erro_que_o_assistente_le() -> None:
    aplicacao = AplicacaoEmMemoria()

    resultado = _com_cliente(
        aplicacao,
        lambda c: c.call_tool(REGISTRAR, {"itens": [_item(contexto="Ver com a@b.com")]}),
    )

    assert resultado.is_error
    assert "e-mail" in str(resultado.content[0].model_dump()["text"])
    assert _chamar(aplicacao, CONSULTAR)["itens"] == []


def test_nao_ha_ferramenta_que_mude_prioridade_ou_andamento() -> None:
    ferramentas = _com_cliente(AplicacaoEmMemoria(), lambda c: c.list_tools()).tools
    da_fila = {f.name: f for f in ferramentas if "fila" in f.name}

    assert set(da_fila) == {REGISTRAR, CONSULTAR}
    assert "andamento" not in str(da_fila[REGISTRAR].input_schema)
    assert "não cria card" in (da_fila[REGISTRAR].description or "").lower()


def test_as_instrucoes_mandam_o_que_nao_foi_estudado_para_a_fila() -> None:
    assert REGISTRAR in INSTRUCOES
    assert "ainda não estudou" in INSTRUCOES


def test_a_pwa_lista_muda_prioridade_e_andamento() -> None:
    aplicacao = AplicacaoEmMemoria()
    _chamar(
        aplicacao,
        REGISTRAR,
        itens=[_item("Webhooks", prioridade="baixa"), _item("Métodos HTTP", prioridade="alta")],
    )
    cliente = aplicacao.cliente()
    http, webhooks = cliente.get(ROTA).json()
    assert [http["nome"], webhooks["nome"]] == ["Métodos HTTP", "Webhooks"]

    mudado = cliente.patch(f"{ROTA}/{webhooks['item_id']}", json={"andamento": "em_estudo"})
    priorizado = cliente.patch(f"{ROTA}/{http['item_id']}", json={"prioridade": "baixa"})

    assert (mudado.status_code, priorizado.status_code) == (204, 204)
    assert [(i["nome"], i["prioridade"], i["andamento"]) for i in cliente.get(ROTA).json()] == [
        ("Webhooks", "baixa", "em_estudo"),
        ("Métodos HTTP", "baixa", "pendente"),
    ]
    assert cliente.get("/api/propostas").json() == []


def test_a_pwa_recebe_erro_claro() -> None:
    cliente = AplicacaoEmMemoria().cliente()

    sumido = cliente.patch(f"{ROTA}/{UUID(int=404)}", json={"prioridade": "alta"})
    invalido = cliente.patch(f"{ROTA}/{UUID(int=404)}", json={"andamento": "feito"})

    assert (sumido.status_code, sumido.json()["erro"]) == (404, "item_da_fila_nao_encontrado")
    assert (invalido.status_code, invalido.json()["erro"]) == (422, "pedido_invalido")


def test_a_pwa_descarta_o_assistente_nao_recria_e_da_para_restaurar() -> None:
    aplicacao = AplicacaoEmMemoria()
    _chamar(aplicacao, REGISTRAR, itens=[_item("Webhooks"), _item("Métodos HTTP")])
    cliente = aplicacao.cliente()
    webhooks = next(i for i in cliente.get(ROTA).json() if i["nome"] == "Webhooks")

    assert cliente.post(f"{ROTA}/{webhooks['item_id']}/descartar").status_code == 204

    consulta = _chamar(aplicacao, CONSULTAR)
    assert [i["nome"] for i in consulta["itens"]] == ["Métodos HTTP"]
    assert consulta["descartados"] == [{"nome": "Webhooks", "area": "Sistemas Distribuídos"}]
    [registro] = _chamar(aplicacao, REGISTRAR, itens=[_item("Webhooks")])["registros"]
    assert registro["desfecho"] == "descartado"
    assert registro["item"]["descartado_em"] is not None
    na_pwa = [(i["nome"], i["descartado_em"] is None) for i in cliente.get(ROTA).json()]
    assert na_pwa == [("Métodos HTTP", True), ("Webhooks", False)]

    assert cliente.post(f"{ROTA}/{webhooks['item_id']}/restaurar").status_code == 204

    assert len(_chamar(aplicacao, CONSULTAR)["itens"]) == 2
    assert _chamar(aplicacao, CONSULTAR)["descartados"] == []


def test_descartar_o_que_nao_existe_e_404() -> None:
    resposta = AplicacaoEmMemoria().cliente().post(f"{ROTA}/{UUID(int=404)}/descartar")

    assert (resposta.status_code, resposta.json()["erro"]) == (404, "item_da_fila_nao_encontrado")
