"""Na nuvem: sem pedido local, endereço dito pelo Worker e a porta das rotinas (ADR 0065)."""

from __future__ import annotations

from contextlib import AbstractContextManager

import pytest
from fastapi.testclient import TestClient
from starlette.responses import PlainTextResponse
from starlette.types import Receive, Scope, Send

from estudos.plataforma import api
from estudos.plataforma.acesso import CABECALHO_DO_ENDERECO, Porteiro, SoEntraComLogin
from estudos.plataforma.api import CasosDeUsoDaApi, criar_app
from estudos.plataforma.configuracao import AplicacaoDoAccess, ConfiguracaoDoAccess
from tests.plataforma.access_de_teste import (
    CONFIGURACAO,
    MCP,
    PWA,
    ROTINAS,
    AccessDeTeste,
    ChavesDeTeste,
)
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria, cliente_local

CABECALHO = "Cf-Access-Jwt-Assertion"
LOCAL = ("127.0.0.1", 50000)
ENDERECO_DO_GOOGLE = "https://sabia-abc123.a.run.app"
APROVAR = "/api/conceitos/1/aprovar"


@pytest.fixture(scope="module")
def access() -> AccessDeTeste:
    return AccessDeTeste()


async def _dentro(scope: Scope, receive: Receive, send: Send) -> None:
    await PlainTextResponse("dentro")(scope, receive, send)


def _pedir(
    porteiro: Porteiro | None,
    aplicacao: AplicacaoDoAccess,
    metodo: str,
    caminho: str,
    comprovante: str | None,
) -> int:
    """Um pedido como o Worker o repassa: o `Host` é o do Google; o público vai no cabeçalho."""
    cliente = TestClient(SoEntraComLogin(_dentro, porteiro, True), base_url=ENDERECO_DO_GOOGLE)
    cabecalhos = {CABECALHO_DO_ENDERECO: aplicacao.endereco}
    if comprovante is not None:
        cabecalhos[CABECALHO] = comprovante
    return int(cliente.request(metodo, caminho, headers=cabecalhos).status_code)


def test_na_nuvem_o_pedido_que_parece_local_tambem_precisa_de_login(access: AccessDeTeste) -> None:
    for porteiro in (None, access.porteiro):
        cliente = TestClient(
            SoEntraComLogin(_dentro, porteiro, True), base_url="http://127.0.0.1:8080", client=LOCAL
        )

        assert cliente.get("/api/sessao").status_code == 403


def test_o_endereco_publico_vem_do_cabecalho_do_worker(access: AccessDeTeste) -> None:
    pwa, mcp = access.comprovante(PWA.aud), access.comprovante(MCP.aud)

    assert _pedir(access.porteiro, PWA, "GET", "/api/sessao", pwa) == 200
    assert _pedir(access.porteiro, MCP, "POST", "/mcp", mcp) == 200
    assert _pedir(access.porteiro, PWA, "GET", "/api/sessao", None) == 403


def test_dizer_outro_endereco_nao_troca_o_que_o_comprovante_abre(access: AccessDeTeste) -> None:
    for aud in (MCP.aud, ROTINAS.aud):
        assert _pedir(access.porteiro, PWA, "POST", APROVAR, access.comprovante(aud)) == 403


def test_sem_o_cabecalho_ou_com_dois_ninguem_entra(access: AccessDeTeste) -> None:
    cliente = TestClient(
        SoEntraComLogin(_dentro, access.porteiro, True), base_url=f"https://{PWA.endereco}"
    )
    login = (CABECALHO, access.comprovante(PWA.aud))
    endereco = (CABECALHO_DO_ENDERECO, PWA.endereco)

    assert cliente.get("/", headers=[login]).status_code == 403
    assert cliente.get("/", headers=[login, endereco, endereco]).status_code == 403
    assert cliente.get("/", headers=[login, endereco]).status_code == 200


def test_no_notebook_o_cabecalho_do_worker_nao_vale_nada(access: AccessDeTeste) -> None:
    cliente = TestClient(
        SoEntraComLogin(_dentro, access.porteiro), base_url=ENDERECO_DO_GOOGLE, client=LOCAL
    )
    cabecalhos = {CABECALHO: access.comprovante(PWA.aud), CABECALHO_DO_ENDERECO: PWA.endereco}

    assert cliente.get("/api/sessao", headers=cabecalhos).status_code == 403


# ------------------------------------------------------------------ a porta das rotinas


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [("GET", "/api/conferencia"), ("POST", "/api/conferencia"), ("POST", "/api/lembrete/enviar")],
)
def test_as_rotinas_abrem_so_as_rotas_delas(
    metodo: str, caminho: str, access: AccessDeTeste
) -> None:
    assert _pedir(access.porteiro, ROTINAS, metodo, caminho, access.comprovante(ROTINAS.aud)) == 200
    assert _pedir(access.porteiro, ROTINAS, metodo, caminho, None) == 403
    assert _pedir(access.porteiro, ROTINAS, metodo, caminho, access.comprovante(PWA.aud)) == 403


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("POST", APROVAR),
        ("GET", "/api/sessao"),
        ("GET", "/"),
        ("POST", "/mcp"),
        ("GET", "/api/lembrete"),
        ("GET", "/api/lembrete/enviar"),
        ("PUT", "/api/conferencia"),
        ("POST", "/api/conferencia/"),
        ("POST", "/api/conferencia/../propostas/aprovar-tudo"),
    ],
)
def test_as_rotinas_nao_abrem_mais_nada(metodo: str, caminho: str, access: AccessDeTeste) -> None:
    comprovante = access.comprovante(ROTINAS.aud)

    assert _pedir(access.porteiro, ROTINAS, metodo, caminho, comprovante) == 403


def test_sem_a_porta_das_rotinas_configurada_ela_nao_existe(access: AccessDeTeste) -> None:
    sem_rotinas = ConfiguracaoDoAccess(equipe=CONFIGURACAO.equipe, pwa=PWA, mcp=MCP)
    porteiro = Porteiro(sem_rotinas, chaves=ChavesDeTeste(access.chave))
    comprovante = access.comprovante(ROTINAS.aud)

    assert _pedir(porteiro, ROTINAS, "GET", "/api/conferencia", comprovante) == 403


# ------------------------------------------------------------------ o servidor montado


def _definir(monkeypatch: pytest.MonkeyPatch, **mais: str) -> None:
    ambiente = {
        "ESTUDOS_BANCO_URL": "postgresql+psycopg://x:x@127.0.0.1:1/x",
        "ESTUDOS_ACCESS_EQUIPE": CONFIGURACAO.equipe,
        "ESTUDOS_ACCESS_PWA_ENDERECO": PWA.endereco,
        "ESTUDOS_ACCESS_PWA_AUD": PWA.aud,
        "ESTUDOS_ACCESS_MCP_ENDERECO": MCP.endereco,
        "ESTUDOS_ACCESS_MCP_AUD": MCP.aud,
        "ESTUDOS_AVISO_SERVIDOR_URL": "https://hc-ping.com/teste",
        **mais,
    }
    for variavel, valor in ambiente.items():
        monkeypatch.setenv(variavel, valor)


def test_o_modo_nuvem_vem_da_configuracao(monkeypatch: pytest.MonkeyPatch) -> None:
    _definir(monkeypatch)
    assert cliente_local(api.criar_app_do_ambiente()).get("/api/saude").status_code == 200

    _definir(monkeypatch, ESTUDOS_NUVEM="sim")
    assert cliente_local(api.criar_app_do_ambiente()).get("/api/saude").status_code == 403


def test_o_sinal_de_vida_sai_ao_fim_da_rodada_do_lembrete() -> None:
    sinais: list[str] = []
    app = criar_app(
        AplicacaoEmMemoria().transacao, ao_fim_do_lembrete=lambda: sinais.append("vivo")
    )

    assert cliente_local(app).post("/api/lembrete/enviar").status_code == 200
    assert sinais == ["vivo"]


def test_se_a_rodada_quebra_o_sinal_nao_sai() -> None:
    def quebrada() -> AbstractContextManager[CasosDeUsoDaApi]:
        raise RuntimeError("sem banco")

    sinais: list[str] = []
    app = criar_app(quebrada, ao_fim_do_lembrete=lambda: sinais.append("vivo"))

    cliente = cliente_local(app, raise_server_exceptions=False)
    assert cliente.post("/api/lembrete/enviar").status_code == 500
    assert sinais == []


@pytest.mark.parametrize(("nuvem", "ligado"), [("nao", False), ("sim", True)])
def test_so_na_nuvem_o_servidor_manda_o_sinal(
    nuvem: str, ligado: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    _definir(monkeypatch, ESTUDOS_NUVEM=nuvem)
    vistos: list[object] = []

    def espiar(*_: object, **opcoes: object) -> None:
        vistos.append(opcoes["ao_fim_do_lembrete"])

    monkeypatch.setattr(api, "criar_app", espiar)
    api.criar_app_do_ambiente()

    assert [visto is not None for visto in vistos] == [ligado]


def test_na_nuvem_o_mcp_nao_deixa_conexao_aberta(access: AccessDeTeste) -> None:
    app = criar_app(AplicacaoEmMemoria().transacao, porteiro=access.porteiro, na_nuvem=True)
    cabecalhos = {
        CABECALHO: access.comprovante(MCP.aud),
        CABECALHO_DO_ENDERECO: MCP.endereco,
        "Accept": "application/json, text/event-stream",
    }
    pedido = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}

    with TestClient(app, base_url=ENDERECO_DO_GOOGLE) as cliente:
        escuta = cliente.get("/mcp", headers=cabecalhos)
        ferramentas = cliente.post("/mcp", headers=cabecalhos, json=pedido)

    assert (escuta.status_code, escuta.headers["allow"]) == (405, "POST")
    assert ferramentas.status_code == 200
    assert ferramentas.json()["result"]["tools"]
