"""O diário de dúvidas pelas duas portas: o MCP do assistente e a REST da PWA (ADR 0053)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

import anyio
from mcp import Client

from estudos.plataforma.servidor_mcp import INSTRUCOES, criar_servidor_mcp
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

REGISTRAR = "registrar_duvida"
CONSULTAR = "consultar_duvidas"
ROTA = "/api/duvidas"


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


def _pergunta(texto: str = "Por que o webhook repete?", **mudancas: Any) -> dict[str, Any]:
    return {"pergunta": texto, "origem": "projeto", "origem_detalhe": "automações", **mudancas}


def test_o_assistente_anota_e_nada_vira_card() -> None:
    aplicacao = AplicacaoEmMemoria()

    resposta = _chamar(aplicacao, REGISTRAR, duvidas=[_pergunta()])

    [anotacao] = resposta["anotacoes"]
    assert anotacao["desfecho"] == "criada"
    assert anotacao["duvida"]["origem_detalhe"] == "automações"
    assert anotacao["duvida"]["resolvida_em"] is None
    assert _chamar(aplicacao, "listar_propostas")["propostas"] == []
    assert _chamar(aplicacao, "consultar_fila_de_aprendizado")["itens"] == []


def test_o_assistente_ve_o_que_ele_resolveu_e_o_que_recusou() -> None:
    aplicacao = AplicacaoEmMemoria()
    anotadas = _chamar(
        aplicacao,
        REGISTRAR,
        duvidas=[_pergunta("O que é CORS?"), _pergunta("Para que serve um índice?")],
    )["anotacoes"]
    cors, indice = (a["duvida"]["duvida_id"] for a in anotadas)
    api = aplicacao.cliente()
    resolvida = api.post(f"{ROTA}/{cors}/resolver", json={"entendimento": "Quem pode chamar."})
    assert resolvida.status_code == 204
    assert api.post(f"{ROTA}/{indice}/descartar").status_code == 204

    diario = _chamar(aplicacao, CONSULTAR)

    assert diario["abertas"] == []
    assert [d["entendimento"] for d in diario["resolvidas"]] == ["Quem pode chamar."]
    assert diario["descartadas"] == ["Para que serve um índice?"]
    repetida = _chamar(aplicacao, REGISTRAR, duvidas=[_pergunta("Para que serve um índice?")])
    assert repetida["anotacoes"][0]["desfecho"] == "descartada"


def test_as_instrucoes_e_as_descricoes_dizem_o_que_o_assistente_nao_faz() -> None:
    assert REGISTRAR in INSTRUCOES
    ferramentas = _com_cliente(AplicacaoEmMemoria(), lambda c: c.list_tools()).tools
    descricoes = {f.name: f.description or "" for f in ferramentas}
    assert "Só ele resolve" in descricoes[REGISTRAR]
    assert "dado pessoal" in descricoes[REGISTRAR]
    decidem = ("resolver_duvida", "descartar_duvida", "reabrir_duvida", "restaurar_duvida")
    assert not set(decidem) & set(descricoes)


def test_pela_pwa_ele_anota_resolve_reabre_descarta_e_restaura() -> None:
    api = AplicacaoEmMemoria().cliente()

    criada = api.post(ROTA, json={"pergunta": "O que é idempotência?"})

    assert criada.status_code == 201
    assert criada.json()["desfecho"] == "criada"
    duvida_id = criada.json()["duvida"]["duvida_id"]

    def unica() -> dict[str, Any]:
        [duvida] = api.get(ROTA).json()
        return dict(duvida)

    assert api.post(f"{ROTA}/{duvida_id}/resolver", json={}).status_code == 204
    assert unica()["resolvida_em"] is not None
    assert api.post(f"{ROTA}/{duvida_id}/reabrir").status_code == 204
    assert unica()["resolvida_em"] is None
    assert api.post(f"{ROTA}/{duvida_id}/descartar").status_code == 204
    assert unica()["descartada_em"] is not None
    assert api.post(f"{ROTA}/{duvida_id}/restaurar").status_code == 204
    assert unica()["descartada_em"] is None


def test_erros_chegam_com_o_status_certo() -> None:
    api = AplicacaoEmMemoria().cliente()
    nada = UUID(int=900)

    assert api.post(f"{ROTA}/{nada}/resolver", json={}).status_code == 404
    pessoal = api.post(ROTA, json={"pergunta": "Por que fulano@exemplo.com falha?"})
    assert pessoal.status_code == 422
    assert "dado pessoal" in pessoal.json()["mensagem"]
    assert api.post(ROTA, json={"pergunta": "   "}).status_code == 422
    assert api.post(ROTA, json={"pergunta": "Ok?", "conceito_id": str(nada)}).status_code == 404
    assert api.get(ROTA).json() == []
