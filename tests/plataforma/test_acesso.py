"""Quem entra: no notebook, sem login; de fora, só com o comprovante certo (ADR 0028).

O `cloudflared` roda no próprio computador, então um pedido da internet também chega de
`127.0.0.1`. Por isso os pedidos "públicos" daqui têm o cliente local e o endereço público.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from starlette.responses import PlainTextResponse
from starlette.types import Receive, Scope, Send
from starlette.websockets import WebSocketDisconnect

from estudos.plataforma.acesso import Porteiro, SoEntraComLogin
from estudos.plataforma.api import criar_app, criar_app_do_ambiente
from tests.plataforma.access_de_teste import (
    CONFIGURACAO,
    MCP,
    PWA,
    AccessDeTeste,
    chave_nova,
    chaves_publicadas,
)
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria, cliente_local

CABECALHO = "Cf-Access-Jwt-Assertion"
LOCAL = ("127.0.0.1", 50000)


@pytest.fixture(scope="module")
def access() -> AccessDeTeste:
    return AccessDeTeste()


async def _dentro(scope: Scope, receive: Receive, send: Send) -> None:
    await PlainTextResponse("dentro")(scope, receive, send)


def _de_fora(endereco: str, porteiro: Porteiro | None) -> TestClient:
    return TestClient(
        SoEntraComLogin(_dentro, porteiro), base_url=f"https://{endereco}", client=LOCAL
    )


def _status(cliente: TestClient, caminho: str, comprovante: str | None) -> int:
    cabecalhos = {} if comprovante is None else {CABECALHO: comprovante}
    return int(cliente.get(caminho, headers=cabecalhos).status_code)


# ------------------------------------------------------------------ no notebook


@pytest.mark.parametrize("host", ["127.0.0.1:8000", "localhost:8000", "127.0.0.1", "[::1]:8000"])
def test_no_notebook_continua_sem_login(host: str, access: AccessDeTeste) -> None:
    for porteiro in (None, access.porteiro):
        cliente = TestClient(SoEntraComLogin(_dentro, porteiro), client=LOCAL)

        assert cliente.get("/api/sessao", headers={"host": host}).status_code == 200
        assert cliente.get("/mcp", headers={"host": host}).status_code == 200


@pytest.mark.parametrize(
    "cabecalho",
    ["Cf-Connecting-Ip", "Cf-Ray", CABECALHO, "X-Forwarded-For", "X-Forwarded-Host", "Forwarded"],
)
def test_quem_passou_por_um_proxy_nao_e_local_mesmo_dizendo_ser(cabecalho: str) -> None:
    cliente = TestClient(
        SoEntraComLogin(_dentro, None), base_url="http://127.0.0.1:8000", client=LOCAL
    )

    assert cliente.get("/api/sessao", headers={cabecalho: "qualquer"}).status_code == 403


def test_quem_vem_de_outra_maquina_nao_e_local_mesmo_dizendo_ser() -> None:
    cliente = TestClient(
        SoEntraComLogin(_dentro, None),
        base_url="http://127.0.0.1:8000",
        client=("192.168.0.20", 50000),
    )

    assert cliente.get("/api/sessao").status_code == 403


@pytest.mark.parametrize(
    "host", ["127.0.0.1.exemplo.com", "localhost.exemplo.com", "[::1].exemplo.com", ""]
)
def test_endereco_que_so_parece_local_e_recusado(host: str) -> None:
    cliente = TestClient(SoEntraComLogin(_dentro, None), client=LOCAL)

    assert cliente.get("/api/sessao", headers={"host": host}).status_code == 403


@pytest.mark.parametrize(
    "origem", ["http://127.0.0.1:8000", "http://localhost:5173", "http://[::1]:5173"]
)
def test_pagina_aberta_no_proprio_notebook_continua_entrando(origem: str) -> None:
    cliente = TestClient(
        SoEntraComLogin(_dentro, None), base_url="http://127.0.0.1:8000", client=LOCAL
    )

    assert cliente.post("/api/propostas", headers={"origin": origem}).status_code == 200


@pytest.mark.parametrize(
    "origem", ["https://site.exemplo.com", "null", "http://localhost.exemplo.com"]
)
def test_um_site_aberto_no_navegador_nao_usa_o_servidor_local(origem: str) -> None:
    cliente = TestClient(
        SoEntraComLogin(_dentro, None), base_url="http://127.0.0.1:8000", client=LOCAL
    )

    assert cliente.post("/mcp", headers={"origin": origem}).status_code == 403


# ------------------------------------------------------------------ de fora


def test_sem_configuracao_nada_de_fora_entra(access: AccessDeTeste) -> None:
    cliente = _de_fora(PWA.endereco, None)

    assert _status(cliente, "/api/sessao", access.comprovante(PWA.aud)) == 403


@pytest.mark.parametrize("caminho", ["/", "/api/sessao", "/docs", "/openapi.json", "/mcpx"])
def test_o_login_da_pwa_abre_a_pwa_e_a_api(caminho: str, access: AccessDeTeste) -> None:
    cliente = _de_fora(PWA.endereco, access.porteiro)

    assert _status(cliente, caminho, access.comprovante(PWA.aud)) == 200
    assert _status(cliente, caminho, None) == 403


@pytest.mark.parametrize("caminho", ["/mcp", "/mcp/"])
def test_o_login_do_mcp_abre_o_mcp(caminho: str, access: AccessDeTeste) -> None:
    cliente = _de_fora(MCP.endereco, access.porteiro)

    assert _status(cliente, caminho, access.comprovante(MCP.aud)) == 200
    assert _status(cliente, caminho, None) == 403


@pytest.mark.parametrize(
    ("endereco", "caminho", "aud"),
    [
        # O login do conector nunca alcança a aprovação, em nenhum dos dois endereços.
        (PWA.endereco, "/api/conceitos/1/aprovar", MCP.aud),
        (MCP.endereco, "/api/conceitos/1/aprovar", MCP.aud),
        (PWA.endereco, "/", MCP.aud),
        # Nem o da PWA vale no MCP.
        (MCP.endereco, "/mcp", PWA.aud),
        (PWA.endereco, "/mcp", PWA.aud),
        # Cada endereço só atende o que é dele, mesmo com o comprovante certo do caminho.
        (MCP.endereco, "/api/sessao", PWA.aud),
        (PWA.endereco, "/mcp", MCP.aud),
        # Endereço que não está na configuração (ex.: um site que aponta para 127.0.0.1).
        ("outro.exemplo.com", "/api/sessao", PWA.aud),
    ],
)
def test_cada_login_so_abre_o_que_e_dele(
    endereco: str, caminho: str, aud: str, access: AccessDeTeste
) -> None:
    cliente = _de_fora(endereco, access.porteiro)

    assert _status(cliente, caminho, access.comprovante(aud)) == 403


def test_comprovante_vencido_e_recusado(access: AccessDeTeste) -> None:
    vencido = access.comprovante(PWA.aud, exp=datetime.now(UTC) - timedelta(minutes=5))

    assert _status(_de_fora(PWA.endereco, access.porteiro), "/api/sessao", vencido) == 403


def test_um_pequeno_atraso_do_relogio_do_notebook_e_tolerado(access: AccessDeTeste) -> None:
    quase = access.comprovante(PWA.aud, exp=datetime.now(UTC) - timedelta(seconds=5))

    assert _status(_de_fora(PWA.endereco, access.porteiro), "/api/sessao", quase) == 200


@pytest.mark.parametrize("campo", ["exp", "iss", "aud"])
def test_comprovante_sem_campo_obrigatorio_e_recusado(campo: str, access: AccessDeTeste) -> None:
    incompleto = access.comprovante(PWA.aud, sem=campo)

    assert _status(_de_fora(PWA.endereco, access.porteiro), "/api/sessao", incompleto) == 403


def test_comprovante_de_outra_equipe_e_recusado(access: AccessDeTeste) -> None:
    de_outra = access.comprovante(PWA.aud, iss="https://outra.cloudflareaccess.com")

    assert _status(_de_fora(PWA.endereco, access.porteiro), "/api/sessao", de_outra) == 403


def test_assinatura_ou_chave_falsa_e_recusada(access: AccessDeTeste) -> None:
    cliente = _de_fora(PWA.endereco, access.porteiro)
    outra_chave = access.comprovante(PWA.aud, chave=chave_nova())
    kid_desconhecido = access.comprovante(PWA.aud, kid="nao-existe")
    dados = {"iss": CONFIGURACAO.emissor, "aud": [PWA.aud], "exp": 4_000_000_000}
    sem_assinatura = jwt.encode(dados, "", algorithm="none", headers={"kid": "chave-1"})
    simetrico = jwt.encode(dados, "s" * 64, algorithm="HS256", headers={"kid": "chave-1"})

    for falso in (outra_chave, kid_desconhecido, sem_assinatura, simetrico, "lixo", ""):
        assert _status(cliente, "/api/sessao", falso) == 403, falso


@pytest.mark.parametrize(
    "falha", [jwt.PyJWKClientConnectionError("sem rede"), ValueError("resposta não é JSON")]
)
def test_sem_conseguir_as_chaves_da_equipe_ninguem_entra(
    falha: Exception, access: AccessDeTeste, monkeypatch: pytest.MonkeyPatch
) -> None:
    chaves = jwt.PyJWKClient(CONFIGURACAO.url_das_chaves)

    def falhar() -> None:
        raise falha

    monkeypatch.setattr(chaves, "fetch_data", falhar)
    cliente = _de_fora(PWA.endereco, Porteiro(CONFIGURACAO, chaves=chaves))

    assert _status(cliente, "/api/sessao", access.comprovante(PWA.aud)) == 403


def test_as_chaves_vem_do_endereco_publicado_pela_equipe() -> None:
    assert CONFIGURACAO.emissor == "https://equipe-de-teste.cloudflareaccess.com"
    assert CONFIGURACAO.url_das_chaves == (
        "https://equipe-de-teste.cloudflareaccess.com/cdn-cgi/access/certs"
    )


def test_a_recusa_usa_o_corpo_de_erro_da_api_e_nao_conta_o_motivo(
    access: AccessDeTeste, caplog: pytest.LogCaptureFixture
) -> None:
    comprovante = access.comprovante(MCP.aud)

    resposta = _de_fora(PWA.endereco, access.porteiro).get(
        "/api/sessao", headers={CABECALHO: comprovante}
    )

    assert resposta.json() == {
        "erro": "acesso_negado",
        "mensagem": "Este pedido não tem um login válido para esta parte da plataforma.",
    }
    # O motivo vai para o log do servidor, sem o comprovante.
    assert "InvalidAudienceError" in caplog.text
    assert comprovante not in caplog.text


def test_conexao_websocket_de_fora_tambem_e_recusada() -> None:
    cliente = TestClient(SoEntraComLogin(_dentro, None), client=LOCAL)

    with pytest.raises(WebSocketDisconnect), cliente.websocket_connect("/mcp"):
        pass


# ------------------------------------------------------------------ ligado na API


def test_a_api_e_a_pwa_ficam_atras_do_login(access: AccessDeTeste, tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<!doctype html><title>PWA</title>", encoding="utf-8")
    app = criar_app(
        AplicacaoEmMemoria().transacao, pasta_do_front=tmp_path, porteiro=access.porteiro
    )
    cliente = TestClient(app, base_url=f"https://{PWA.endereco}", client=LOCAL)
    com_login = {CABECALHO: access.comprovante(PWA.aud)}

    for caminho in ("/", "/api/sessao"):
        assert cliente.get(caminho).status_code == 403
        assert cliente.get(caminho, headers=com_login).status_code == 200


def test_sem_porteiro_a_api_recusa_o_que_vem_de_fora() -> None:
    app = criar_app(AplicacaoEmMemoria().transacao)

    de_fora = TestClient(app, base_url=f"https://{PWA.endereco}", client=LOCAL)

    assert de_fora.get("/api/saude").status_code == 403
    assert cliente_local(app).get("/api/saude").status_code == 200


def test_o_servidor_liga_o_login_a_partir_das_variaveis_de_ambiente(
    access: AccessDeTeste, monkeypatch: pytest.MonkeyPatch
) -> None:
    ambiente = {
        # O banco não é tocado por /api/saude.
        "ESTUDOS_BANCO_URL": "postgresql+psycopg://x:x@127.0.0.1:1/x",
        "ESTUDOS_ACCESS_EQUIPE": CONFIGURACAO.equipe,
        "ESTUDOS_ACCESS_PWA_ENDERECO": PWA.endereco,
        "ESTUDOS_ACCESS_PWA_AUD": PWA.aud,
        "ESTUDOS_ACCESS_MCP_ENDERECO": MCP.endereco,
        "ESTUDOS_ACCESS_MCP_AUD": MCP.aud,
    }
    for variavel, valor in ambiente.items():
        monkeypatch.setenv(variavel, valor)
    buscas: list[str] = []

    def buscar_sem_rede(cliente_de_chaves: jwt.PyJWKClient) -> object:
        buscas.append(cliente_de_chaves.uri)
        return chaves_publicadas(access.chave)

    monkeypatch.setattr(jwt.PyJWKClient, "fetch_data", buscar_sem_rede)

    cliente = TestClient(criar_app_do_ambiente(), base_url=f"https://{PWA.endereco}", client=LOCAL)
    resposta = cliente.get("/api/saude", headers={CABECALHO: access.comprovante(PWA.aud)})

    assert resposta.status_code == 200
    assert buscas == [CONFIGURACAO.url_das_chaves]
