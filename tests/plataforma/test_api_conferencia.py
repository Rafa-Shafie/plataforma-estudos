"""A conferência pela API: o que o programa do notebook lê e escreve (ADR 0046)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from estudos.ingestao.aplicacao.registrar_despejo import ConceitoNovoDoDespejo
from estudos.pratica.contratos.card import CardProposto
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

DESPEJO = "Vi na aula que o status de não encontrado é o 404."


def _com_um_despejo() -> TestClient:
    aplicacao = AplicacaoEmMemoria()
    cliente = aplicacao.cliente()
    resposta = cliente.put("/api/automacao", json={"ligada": True, "conferencia": True})
    assert resposta.status_code == 204
    # O despejo entra como o assistente o mandaria, pelo mesmo caso de uso do MCP.
    aplicacao.casos.registrar_despejo().executar(
        texto=DESPEJO,
        conceitos_novos=[
            ConceitoNovoDoDespejo(
                nome="Status HTTP",
                area="Web",
                cards=(
                    CardProposto(frente="Status de não encontrado?", verso="200", modelo="GPT Sol"),
                ),
            )
        ],
    )
    return cliente


def test_o_card_espera_e_o_programa_recebe_o_contexto() -> None:
    cliente = _com_um_despejo()

    [para_conferir] = cliente.get("/api/conferencia").json()
    [proposta] = cliente.get("/api/propostas").json()
    painel = cliente.get("/api/automacao").json()

    assert para_conferir["conceito"] == "Status HTTP"
    assert para_conferir["texto_de_origem"] == DESPEJO
    assert para_conferir["modelo_declarado"] == "GPT Sol"
    assert proposta["cards"][0]["aguarda_conferencia"] is True
    assert (painel["conferencia"], painel["esperando_conferencia"]) == (True, 1)
    assert cliente.get("/api/sessao").json()["novos"] == []


def test_o_parecer_poe_o_card_na_revisao_ja_corrigido() -> None:
    cliente = _com_um_despejo()
    [para_conferir] = cliente.get("/api/conferencia").json()

    resposta = cliente.post(
        "/api/conferencia",
        json={
            "card_id": para_conferir["card_id"],
            "veredito": "corrigir",
            "motivo": "200 é OK.",
            "modelo": "claude-opus-5-5",
            "verso": "404",
        },
    )

    assert resposta.json() == {"resultado": "corrigido"}
    [novo] = cliente.get("/api/sessao").json()["novos"]
    assert novo["verso"] == "404"
    [entrou] = cliente.get("/api/automacao").json()["entraram"]
    assert entrou["conferencia"] == {
        "veredito": "corrigir",
        "motivo": "200 é OK.",
        "modelo": "claude-opus-5-5",
        "antes_frente": "Status de não encontrado?",
        "antes_verso": "200",
    }
    assert cliente.get("/api/conferencia").json() == []


def test_parecer_incompleto_e_recusado() -> None:
    cliente = _com_um_despejo()
    [para_conferir] = cliente.get("/api/conferencia").json()

    resposta = cliente.post(
        "/api/conferencia",
        json={"card_id": para_conferir["card_id"], "veredito": "reter", "modelo": "claude"},
    )

    assert resposta.status_code == 422
    assert resposta.json()["erro"] == "parecer_invalido"


def test_mudar_so_o_primeiro_interruptor_nao_desliga_a_conferencia() -> None:
    cliente = _com_um_despejo()

    cliente.put("/api/automacao", json={"ligada": False})

    painel = cliente.get("/api/automacao").json()
    assert (painel["ligada"], painel["conferencia"]) == (False, True)
    assert cliente.get("/api/conferencia").json() == []
