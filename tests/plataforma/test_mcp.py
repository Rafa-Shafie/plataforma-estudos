"""O contrato das quatro ferramentas do MCP (ADR 0010 e ADR 0027), sem banco."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import anyio
import httpx2
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from estudos.ingestao.aplicacao.registrar_despejo import MAXIMO_DE_CONCEITOS_NOVOS
from estudos.plataforma.api import criar_app
from estudos.plataforma.composicao import CasosDeUso
from estudos.plataforma.servidor_mcp import criar_servidor_mcp, esquema_mcp_em_texto
from tests.plataforma.access_de_teste import MCP, PWA, AccessDeTeste
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

ESQUEMA = Path(__file__).resolve().parents[2] / "docs" / "api" / "mcp.json"
CABECALHO = "Cf-Access-Jwt-Assertion"
FERRAMENTAS = {"consultar_conceitos", "listar_propostas", "registrar_despejo", "propor_cards"}


def _com_cliente[T](aplicacao: AplicacaoEmMemoria, usar: Callable[[Client], Awaitable[T]]) -> T:
    async def rodar() -> T:
        async with Client(criar_servidor_mcp(aplicacao.transacao)) as cliente:
            return await usar(cliente)

    return anyio.run(rodar)


def _chamar(aplicacao: AplicacaoEmMemoria, ferramenta: str, **argumentos: Any) -> dict[str, Any]:
    """Chama a ferramenta e devolve a resposta estruturada; falha se ela der erro."""
    resultado = _com_cliente(aplicacao, lambda c: c.call_tool(ferramenta, argumentos))
    assert not resultado.is_error, resultado.content
    assert resultado.structured_content is not None
    return dict(resultado.structured_content)


def _erro(aplicacao: AplicacaoEmMemoria, ferramenta: str, **argumentos: Any) -> str:
    resultado = _com_cliente(aplicacao, lambda c: c.call_tool(ferramenta, argumentos))
    assert resultado.is_error
    return str(resultado.content[0].model_dump()["text"])


def _despejar(aplicacao: AplicacaoEmMemoria, texto: str = "aula de heap") -> dict[str, Any]:
    return _chamar(
        aplicacao,
        "registrar_despejo",
        texto=texto,
        conceitos_novos=[
            {
                "nome": "Heap",
                "area": "Árvores",
                "nivel": "basico",
                "cards": [{"frente": "O que é um heap?", "verso": "Uma árvore."}],
            }
        ],
    )


# ------------------------------------------------------------------ o que existe


def test_sao_quatro_ferramentas_e_nenhuma_decide_pelo_rafael() -> None:
    ferramentas = _com_cliente(AplicacaoEmMemoria(), lambda c: c.list_tools()).tools

    assert {f.name for f in ferramentas} == FERRAMENTAS
    so_leitura = {f.name for f in ferramentas if f.annotations and f.annotations.read_only_hint}
    assert so_leitura == {"consultar_conceitos", "listar_propostas"}
    for ferramenta in ferramentas:
        assert ferramenta.annotations is not None
        assert not ferramenta.annotations.destructive_hint, ferramenta.name
        assert ferramenta.description, ferramenta.name


def test_o_esquema_versionado_e_o_atual() -> None:
    assert ESQUEMA.is_file(), "Gere o esquema: uv run python scripts/exportar_openapi.py"

    assert ESQUEMA.read_text(encoding="utf-8") == esquema_mcp_em_texto(), (
        "As ferramentas mudaram e docs/api/mcp.json não. "
        "Regere: uv run python scripts/exportar_openapi.py"
    )
    assert {f["name"] for f in json.loads(esquema_mcp_em_texto())["ferramentas"]} == FERRAMENTAS


def test_o_assistente_le_o_que_e_um_conceito_e_o_que_e_uma_area() -> None:
    # Sem isso, o primeiro despejo real usou a disciplina como área e juntou várias ideias.
    ferramentas = json.loads(esquema_mcp_em_texto())["ferramentas"]
    despejo = next(f for f in ferramentas if f["name"] == "registrar_despejo")
    campos = despejo["inputSchema"]["$defs"]["ConceitoNovoIn"]["properties"]

    assert "Uma ideia só" in campos["nome"]["description"]
    assert "3 a 10 perguntas curtas" in campos["nome"]["description"]
    assert "nunca o nome da disciplina" in campos["area"]["description"]


# ------------------------------------------------------------------ cada ferramenta


def test_registrar_despejo_cria_propostas_e_nada_entra_na_revisao() -> None:
    aplicacao = AplicacaoEmMemoria()

    despejo = _despejar(aplicacao)
    propostas = _chamar(aplicacao, "listar_propostas")["propostas"]

    assert not despejo["ja_registrado"]
    assert len(despejo["conceitos_criados"]) == 1
    assert len(despejo["card_ids"]) == 1
    assert despejo["conceitos_reaproveitados"] == []
    [conceito] = propostas
    assert (conceito["nome"], conceito["nivel"], conceito["situacao"]) == (
        "Heap",
        "basico",
        "proposto",
    )
    assert [card["origem"] for card in conceito["cards"]] == ["despejo"]
    sessao = aplicacao.cliente().get("/api/sessao").json()
    assert (sessao["vencidos"], sessao["novos"]) == ([], [])


def test_registrar_despejo_avisa_o_que_reaproveitou_e_o_que_ja_tinha() -> None:
    aplicacao = AplicacaoEmMemoria()
    primeiro = _despejar(aplicacao)

    segundo = _despejar(aplicacao, texto="revisão de heap")
    de_novo = _despejar(aplicacao, texto="revisão de heap")

    assert segundo["conceitos_criados"] == []
    assert segundo["conceitos_reaproveitados"] == [
        {"conceito_id": primeiro["conceitos_criados"][0], "nome": "Heap"}
    ]
    assert segundo["frentes_repetidas"] == ["O que é um heap?"]
    assert de_novo["ja_registrado"]


def test_consultar_conceitos_acha_sem_acento_e_traz_as_frentes() -> None:
    aplicacao = AplicacaoEmMemoria()
    despejo = _despejar(aplicacao)

    consulta = _chamar(aplicacao, "consultar_conceitos", termo="arvores")

    assert consulta == {
        "conceitos": [
            {
                "conceito_id": despejo["conceitos_criados"][0],
                "nome": "Heap",
                "area": "Árvores",
                "nivel": "basico",
                "situacao": "proposto",
                "frentes": ["O que é um heap?"],
            }
        ],
        "ficaram_de_fora": 0,
    }
    assert _chamar(aplicacao, "consultar_conceitos")["conceitos"] != []


def test_propor_cards_usa_a_origem_assistente_e_nao_repete() -> None:
    aplicacao = AplicacaoEmMemoria()
    conceito_id = _despejar(aplicacao)["conceitos_criados"][0]
    cards = [{"frente": "Custo de inserir?", "verso": "O(log n)."}]

    primeiro = _chamar(aplicacao, "propor_cards", conceito_id=conceito_id, cards=cards)
    segundo = _chamar(aplicacao, "propor_cards", conceito_id=conceito_id, cards=cards)

    assert len(primeiro["card_ids"]) == 1
    assert segundo == {"card_ids": [], "frentes_repetidas": ["Custo de inserir?"]}
    [conceito] = _chamar(aplicacao, "listar_propostas")["propostas"]
    assert [card["origem"] for card in conceito["cards"]] == ["despejo", "assistente"]


# ------------------------------------------------------------------ erros


def test_regra_violada_chega_ao_assistente_em_portugues() -> None:
    aplicacao = AplicacaoEmMemoria()
    card = {"frente": "f", "verso": "v"}
    demais = [{"nome": f"c{n}"} for n in range(MAXIMO_DE_CONCEITOS_NOVOS + 1)]

    sem_conceito = _erro(
        aplicacao,
        "propor_cards",
        conceito_id="00000000-0000-0000-0000-0000000000ff",
        cards=[card],
    )
    grande = _erro(aplicacao, "registrar_despejo", texto="t", conceitos_novos=demais)
    vazio = _erro(aplicacao, "registrar_despejo", texto="  ")

    assert "não existe" in sem_conceito
    assert f"no máximo {MAXIMO_DE_CONCEITOS_NOVOS} conceitos" in grande
    assert "não pode ser vazio" in vazio


def test_defeito_interno_nao_vaza_para_o_assistente() -> None:
    class _BancoFora(AplicacaoEmMemoria):
        @contextmanager
        def transacao(self) -> Iterator[CasosDeUso]:
            raise RuntimeError("senha-do-banco")
            yield self.casos

    texto = _erro(_BancoFora(), "listar_propostas")

    assert "listar_propostas" in texto
    assert "senha-do-banco" not in texto


# ------------------------------------------------------------------ por HTTP, atrás do login


def _por_http(base: str, cabecalhos: dict[str, str], modo: str, access: AccessDeTeste) -> set[str]:
    app = criar_app(AplicacaoEmMemoria().transacao, porteiro=access.porteiro)

    async def rodar() -> set[str]:
        with anyio.fail_after(20):
            async with app.router.lifespan_context(app):
                transporte = httpx2.ASGITransport(app=app, client=("127.0.0.1", 50000))
                async with httpx2.AsyncClient(transport=transporte, headers=cabecalhos) as http:
                    destino = streamable_http_client(f"{base}/mcp", http_client=http)
                    async with Client(destino, mode=modo) as cliente:
                        await cliente.call_tool("consultar_conceitos", {})
                        return {f.name for f in (await cliente.list_tools()).tools}

    return anyio.run(rodar)


@pytest.mark.parametrize("modo", ["legacy", "auto"])
def test_no_notebook_o_mcp_responde_sem_login(modo: str) -> None:
    assert _por_http("http://127.0.0.1:8000", {}, modo, AccessDeTeste()) == FERRAMENTAS


@pytest.mark.parametrize("modo", ["legacy", "auto"])
def test_de_fora_o_mcp_responde_com_o_login_do_mcp(modo: str) -> None:
    access = AccessDeTeste()
    cabecalhos = {
        CABECALHO: access.comprovante(MCP.aud),
        # Não sabemos se os assistentes mandam Origin: com o login certo, não importa.
        "Origin": "https://assistente.exemplo.com",
    }

    assert _por_http(f"https://{MCP.endereco}", cabecalhos, modo, access) == FERRAMENTAS


@pytest.mark.parametrize("aud", [PWA.aud, None])
def test_de_fora_sem_o_login_do_mcp_nada_passa(aud: str | None) -> None:
    access = AccessDeTeste()
    app = criar_app(AplicacaoEmMemoria().transacao, porteiro=access.porteiro)
    cliente = TestClient(app, base_url=f"https://{MCP.endereco}", client=("127.0.0.1", 50000))
    cabecalhos = {} if aud is None else {CABECALHO: access.comprovante(aud)}
    pedido = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}

    assert cliente.post("/mcp", json=pedido, headers=cabecalhos).status_code == 403
