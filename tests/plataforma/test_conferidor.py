"""O programa que leva os cards ao segundo modelo e traz os pareceres (ADR 0046)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from estudos.plataforma.conferidor import (
    INSTRUCOES,
    MODELO,
    Balanco,
    ConferenciaFalhou,
    ambiente_sem_chave,
    comando_do_claude,
    conferir,
    ler_pareceres,
    montar_pedido,
)


def _card(card_id: str, texto: str | None = None) -> dict[str, Any]:
    return {
        "card_id": card_id,
        "conceito_id": "c1",
        "conceito": "Status HTTP",
        "area": "Web",
        "nivel": None,
        "frente": f"frente {card_id}",
        "verso": f"verso {card_id}",
        "origem": "despejo",
        "modelo_declarado": "GPT Sol",
        "outras_frentes": [],
        "texto_de_origem": texto,
    }


def _resposta(*pareceres: dict[str, str], modelo: str = MODELO, erro: bool = False) -> str:
    return json.dumps(
        {
            "is_error": erro,
            "result": "limite atingido" if erro else "",
            "modelUsage": {modelo: {}},
            "structured_output": None if erro else {"pareceres": list(pareceres)},
        }
    )


class ApiAnotada:
    def __init__(self, *pendentes: dict[str, Any]) -> None:
        self._pendentes = list(pendentes)
        self.pareceres: list[dict[str, Any]] = []

    def pendentes(self) -> Sequence[dict[str, Any]]:
        return self._pendentes

    def dar_parecer(self, parecer: dict[str, Any]) -> str:
        self.pareceres.append(parecer)
        return {"aprovar": "aprovado", "corrigir": "corrigido", "reter": "retido"}[
            parecer["veredito"]
        ]


def test_o_pedido_manda_cada_texto_uma_vez_so() -> None:
    pedido = json.loads(montar_pedido([_card("a", "aula"), _card("b", "aula"), _card("c")]))

    assert pedido["textos"] == {"texto-1": "aula"}
    assert [c.get("texto") for c in pedido["cards"]] == ["texto-1", "texto-1", None]
    assert "modelo_declarado" not in pedido["cards"][0]


def test_o_conferente_ve_o_tipo_e_os_campos_extras_do_card() -> None:
    multipla = {
        **_card("m"),
        "tipo": "multipla_escolha",
        "detalhes": {"alternativas": ["a", "b", "c"], "correta": 1},
    }

    [enviado] = json.loads(montar_pedido([multipla]))["cards"]

    assert enviado["tipo"] == "multipla_escolha"
    assert enviado["detalhes"] == {"alternativas": ["a", "b", "c"], "correta": 1}


def test_as_instrucoes_explicam_os_tres_tipos_de_card() -> None:
    for tipo in ("pergunta_resposta", "multipla_escolha", "termo"):
        assert tipo in INSTRUCOES


def test_o_claude_vai_sem_ferramentas_sem_conectores_e_preso_ao_modelo() -> None:
    comando = comando_do_claude("claude")

    assert comando[comando.index("--model") + 1] == MODELO
    assert comando[comando.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in comando
    assert "--safe-mode" in comando
    assert "--no-session-persistence" in comando
    assert "--mcp-config" not in comando


def test_nenhuma_chave_de_api_chega_ao_claude() -> None:
    limpo = ambiente_sem_chave(
        {
            "ANTHROPIC_API_KEY": "x",
            "ANTHROPIC_BASE_URL": "x",
            "CLAUDECODE": "1",
            "CLAUDE_CODE_SESSION_ID": "x",
            "PATH": "p",
        }
    )

    assert limpo == {"PATH": "p"}


def test_aplica_cada_parecer_com_o_modelo_que_respondeu() -> None:
    api = ApiAnotada(_card("a"), _card("b"), _card("c"))
    resposta = _resposta(
        {"card_id": "a", "veredito": "aprovar", "motivo": ""},
        {"card_id": "b", "veredito": "corrigir", "motivo": "errado", "verso": "certo"},
        {"card_id": "desconhecido", "veredito": "aprovar", "motivo": ""},
    )

    balanco = conferir(api, lambda pedido: resposta)

    assert balanco == Balanco(enviados=3, aprovado=1, corrigido=1, sem_parecer=1)
    assert [p["card_id"] for p in api.pareceres] == ["a", "b"]
    assert all(p["modelo"] == MODELO for p in api.pareceres)
    assert api.pareceres[1]["verso"] == "certo"


def test_sem_nada_esperando_o_modelo_nem_e_chamado() -> None:
    def chamar(pedido: str) -> str:
        raise AssertionError("não devia chamar o modelo")

    assert conferir(ApiAnotada(), chamar) == Balanco(enviados=0)


@pytest.mark.parametrize(
    "saida",
    [
        _resposta(erro=True),
        _resposta(modelo="claude-haiku-5-5"),
        "não é json",
        json.dumps({"is_error": False, "modelUsage": {MODELO: {}}}),
    ],
    ids=["erro", "outro modelo", "texto solto", "sem pareceres"],
)
def test_resposta_que_nao_presta_nao_aplica_nada(saida: str) -> None:
    with pytest.raises(ConferenciaFalhou):
        ler_pareceres(saida)


def test_um_parecer_recusado_pelo_servidor_nao_derruba_os_outros() -> None:
    class ApiQueRecusaOPrimeiro(ApiAnotada):
        def dar_parecer(self, parecer: dict[str, Any]) -> str:
            if parecer["card_id"] == "a":
                raise ConferenciaFalhou("o servidor respondeu 422")
            return super().dar_parecer(parecer)

    api = ApiQueRecusaOPrimeiro(_card("a"), _card("b"))
    resposta = _resposta(
        {"card_id": "a", "veredito": "reter", "motivo": ""},
        {"card_id": "b", "veredito": "reter", "motivo": "dúvida"},
    )

    assert conferir(api, lambda pedido: resposta) == Balanco(enviados=2, retido=1, recusado=1)


def test_a_tarefa_agendada_chama_o_programa_sem_guardar_senha() -> None:
    pasta = Path(__file__).resolve().parents[2] / "scripts" / "windows"
    script = (pasta / "agendar_conferencia.ps1").read_text(encoding="utf-8-sig")

    assert "scripts\\conferir.py" in script
    assert "-Password" not in script
    assert "ANTHROPIC" not in script
