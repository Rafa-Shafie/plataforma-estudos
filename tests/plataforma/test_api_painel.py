"""A contagem por dia que o Painel lê, e a porta que só abre isso (ADR 0066)."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from estudos.plataforma.acesso import Porteiro
from estudos.plataforma.api import criar_app
from estudos.plataforma.configuracao import AplicacaoDoAccess, ConfiguracaoDoAccess
from tests.plataforma.access_de_teste import (
    CONFIGURACAO,
    MCP,
    PAINEL,
    PWA,
    ROTINAS,
    AccessDeTeste,
    ChavesDeTeste,
    chave_nova,
)
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria
from tests.pratica.aplicacao.cenario import SAO_PAULO

CABECALHO = "Cf-Access-Jwt-Assertion"
CAMINHO = "/api/integracoes/painel/dias"
PROPOSTA = {
    "nome": "Heap",
    "area": "Árvores",
    "cards": [{"frente": f"Pergunta {n}?", "verso": f"Resposta {n}."} for n in range(1, 5)],
}


@pytest.fixture(scope="module")
def access() -> AccessDeTeste:
    return AccessDeTeste()


def _fora(app: AplicacaoEmMemoria, porteiro: Porteiro, endereco: str) -> TestClient:
    """Um pedido pelo endereço público, como o que chega pelo túnel."""
    return TestClient(criar_app(app.transacao, porteiro=porteiro), base_url=f"https://{endereco}")


def _pedir(cliente: TestClient, comprovante: str | None, caminho: str = CAMINHO) -> int:
    cabecalhos = {} if comprovante is None else {CABECALHO: comprovante}
    consulta = {"de": "2026-12-01", "ate": "2026-12-07"}
    return int(cliente.get(caminho, params=consulta, headers=cabecalhos).status_code)


def _cards(cliente: TestClient) -> list[str]:
    feito = cliente.post("/api/propostas", json=PROPOSTA).json()
    cliente.post(f"/api/conceitos/{feito['conceito_id']}/aprovar-com-cards")
    return [card["card_id"] for card in cliente.get("/api/sessao").json()["novos"]]


def _responder(app: AplicacaoEmMemoria, card_id: str, instante: datetime) -> str:
    app.relogio.definir(instante)
    resposta = app.cliente().post(f"/api/cards/{card_id}/resposta", json={"nota": "bom"})
    assert resposta.status_code == 200
    revisao_id: str = resposta.json()["revisao_id"]
    return revisao_id


def _dia(dia: int, hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 12, dia, hora, minuto, tzinfo=SAO_PAULO)


def test_o_token_do_painel_abre_a_contagem(access: AccessDeTeste) -> None:
    cliente = _fora(AplicacaoEmMemoria(), access.porteiro, PWA.endereco)

    assert _pedir(cliente, access.comprovante(PAINEL.aud)) == 200


def test_sem_token_ou_com_token_errado_ninguem_le(access: AccessDeTeste) -> None:
    cliente = _fora(AplicacaoEmMemoria(), access.porteiro, PWA.endereco)
    ontem = datetime.now(SAO_PAULO) - timedelta(days=1)

    assert _pedir(cliente, None) == 403
    assert _pedir(cliente, "nao-e-um-comprovante") == 403
    assert _pedir(cliente, access.comprovante(PAINEL.aud, chave=chave_nova())) == 403
    assert _pedir(cliente, access.comprovante(PAINEL.aud, exp=ontem)) == 403
    for outro in (PWA.aud, MCP.aud, ROTINAS.aud):
        assert _pedir(cliente, access.comprovante(outro)) == 403


@pytest.mark.parametrize(
    ("aplicacao", "metodo", "caminho"),
    [
        (PWA, "GET", "/"),
        (PWA, "GET", "/api/sessao"),
        (PWA, "GET", "/api/conceitos"),
        (PWA, "POST", "/api/propostas"),
        (PWA, "POST", "/api/conceitos/1/aprovar-com-cards"),
        (PWA, "GET", "/api/conferencia"),
        (PWA, "GET", CAMINHO + "/"),
        (PWA, "GET", "/api/integracoes/painel"),
        (PWA, "POST", CAMINHO),
        (MCP, "POST", "/mcp"),
        (MCP, "GET", CAMINHO),
        (ROTINAS, "GET", "/api/conferencia"),
        (ROTINAS, "POST", "/api/lembrete/enviar"),
        (ROTINAS, "GET", CAMINHO),
    ],
)
def test_o_token_do_painel_nao_abre_mais_nada(
    access: AccessDeTeste, aplicacao: AplicacaoDoAccess, metodo: str, caminho: str
) -> None:
    cliente = _fora(AplicacaoEmMemoria(), access.porteiro, aplicacao.endereco)
    cabecalhos = {CABECALHO: access.comprovante(PAINEL.aud)}

    resposta = cliente.request(metodo, caminho, headers=cabecalhos, follow_redirects=False)

    assert resposta.status_code == 403


def test_sem_o_painel_configurado_o_caminho_fica_fechado(access: AccessDeTeste) -> None:
    sem_painel = ConfiguracaoDoAccess(equipe=CONFIGURACAO.equipe, pwa=PWA, mcp=MCP)
    porteiro = Porteiro(sem_painel, chaves=ChavesDeTeste(access.chave))
    cliente = _fora(AplicacaoEmMemoria(), porteiro, PWA.endereco)

    assert _pedir(cliente, access.comprovante(PWA.aud)) == 403
    assert _pedir(cliente, access.comprovante(PAINEL.aud)) == 403


def test_a_resposta_so_traz_a_contagem_e_o_dia_sem_revisao_vem_com_zero() -> None:
    app = AplicacaoEmMemoria()
    primeiro, segundo, terceiro, _ = _cards(app.cliente())
    _responder(app, primeiro, _dia(2, 12))
    _responder(app, segundo, _dia(4, 9))
    _responder(app, terceiro, _dia(4, 10))
    app.relogio.definir(_dia(5, 12))

    resposta = app.cliente().get(CAMINHO, params={"de": "2026-11-20", "ate": "2026-12-20"})

    assert resposta.status_code == 200
    assert resposta.headers["cache-control"] == "no-store"
    assert resposta.json() == {
        "fuso": "America/Sao_Paulo",
        "gerado_em": "2026-12-05T12:00:00-03:00",
        "historico_desde": "2026-12-02",
        "dias": [
            {"dia": "2026-12-02", "revisoes": 1},
            {"dia": "2026-12-03", "revisoes": 0},
            {"dia": "2026-12-04", "revisoes": 2},
            {"dia": "2026-12-05", "revisoes": 0},
        ],
    }


def test_o_dia_vira_as_tres_da_manha() -> None:
    app = AplicacaoEmMemoria()
    primeiro, segundo, _, _ = _cards(app.cliente())
    _responder(app, primeiro, _dia(4, 2, 59))
    _responder(app, segundo, _dia(4, 3))

    resposta = app.cliente().get(CAMINHO, params={"de": "2026-12-03", "ate": "2026-12-04"})

    assert resposta.json()["dias"] == [
        {"dia": "2026-12-03", "revisoes": 1},
        {"dia": "2026-12-04", "revisoes": 1},
    ]


def test_resposta_desfeita_nao_conta() -> None:
    app = AplicacaoEmMemoria()
    primeiro, segundo, _, _ = _cards(app.cliente())
    _responder(app, primeiro, _dia(2, 12))
    revisao = _responder(app, segundo, _dia(2, 13))
    app.cliente().post(f"/api/revisoes/{revisao}/desfazer")

    resposta = app.cliente().get(CAMINHO, params={"de": "2026-12-02", "ate": "2026-12-02"})

    assert resposta.json()["dias"] == [{"dia": "2026-12-02", "revisoes": 1}]


def test_sem_nenhuma_revisao_nao_ha_dia_nem_zero() -> None:
    cliente = AplicacaoEmMemoria().cliente()

    corpo = cliente.get(CAMINHO, params={"de": "2026-12-01", "ate": "2026-12-02"}).json()

    assert corpo["historico_desde"] is None
    assert corpo["dias"] == []


def test_o_pedido_leva_no_maximo_62_dias() -> None:
    cliente = AplicacaoEmMemoria().cliente()

    cabe = cliente.get(CAMINHO, params={"de": "2027-01-01", "ate": "2027-03-03"})
    passa = cliente.get(CAMINHO, params={"de": "2027-01-01", "ate": "2027-03-04"})

    assert cabe.status_code == 200
    assert passa.status_code == 422
    assert passa.json()["erro"] == "periodo_invalido"


@pytest.mark.parametrize(
    "consulta",
    [
        {},
        {"de": "2026-12-01"},
        {"ate": "2026-12-01"},
        {"de": "ontem", "ate": "2026-12-01"},
        {"de": "2026-12-02", "ate": "2026-12-01"},
    ],
)
def test_pedido_sem_datas_ou_invertido_e_recusado(consulta: dict[str, str]) -> None:
    assert AplicacaoEmMemoria().cliente().get(CAMINHO, params=consulta).status_code == 422
