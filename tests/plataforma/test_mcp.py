"""O contrato das ferramentas do MCP (ADR 0010, 0027 e 0043), sem banco."""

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
SO_LEEM = {
    "consultar_conceitos",
    "listar_propostas",
    "consultar_revisoes",
    "consultar_historico",
    "resumo_de_estudo",
    "consultar_despejos",
    "consultar_fila_de_aprendizado",
    "consultar_duvidas",
    "consultar_tentativas",
    "consultar_cursos",
    "consultar_prerequisitos",
}
FERRAMENTAS = SO_LEEM | {
    "registrar_despejo",
    "propor_cards",
    "registrar_na_fila_de_aprendizado",
    "registrar_duvida",
    "registrar_tentativa",
    "registrar_curso",
    "registrar_prerequisitos",
}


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


def test_sao_dezoito_ferramentas_e_nenhuma_decide_pelo_rafael() -> None:
    ferramentas = _com_cliente(AplicacaoEmMemoria(), lambda c: c.list_tools()).tools

    assert {f.name for f in ferramentas} == FERRAMENTAS
    so_leitura = {f.name for f in ferramentas if f.annotations and f.annotations.read_only_hint}
    assert so_leitura == SO_LEEM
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
    assert segundo == {
        "card_ids": [],
        "frentes_repetidas": ["Custo de inserir?"],
        "entraram_na_revisao": [],
        "retidos": [],
        "aguardando_conferencia": [],
    }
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


def test_as_leituras_do_estudo_contam_o_que_ha_sem_entregar_a_resposta() -> None:
    aplicacao = AplicacaoEmMemoria()
    _despejar(aplicacao)
    cliente = aplicacao.cliente()
    [conceito] = cliente.get("/api/propostas").json()
    cliente.post(f"/api/conceitos/{conceito['conceito_id']}/aprovar-com-cards")
    [novo] = cliente.get("/api/sessao").json()["novos"]
    cliente.post(f"/api/cards/{novo['card_id']}/resposta", json={"nota": "errei"})

    revisoes = _chamar(aplicacao, "consultar_revisoes")
    historico = _chamar(aplicacao, "consultar_historico")
    resumo = _chamar(aplicacao, "resumo_de_estudo", area="arvores")
    despejos = _chamar(aplicacao, "consultar_despejos")

    assert (revisoes["feitas_hoje"], revisoes["aguardando"]) == (1, 1)
    assert [r["nota"] for r in historico["revisoes"]] == ["errei"]
    assert historico["revisoes"][0]["revisada_em"].endswith("-03:00")
    assert resumo["por_nota"]["errei"] == 1
    assert [c["frente"] for c in resumo["cards_com_mais_dificuldade"]] == ["O que é um heap?"]
    assert [(d["conceitos"], d["cards"]) for d in despejos["despejos"]] == [(1, 1)]
    respostas = json.dumps([revisoes, historico, resumo, despejos], ensure_ascii=False)
    assert "Uma árvore." not in respostas  # o verso do card
    assert "aula de heap" not in respostas  # o texto do despejo


def test_periodo_invertido_vira_um_erro_que_o_assistente_le() -> None:
    erro = _erro(AplicacaoEmMemoria(), "consultar_historico", de="2026-12-05", ate="2026-12-01")

    assert "começa depois de terminar" in erro


# ------------------------------------------------------------------ aprovação automática


def _ligar(aplicacao: AplicacaoEmMemoria) -> None:
    aplicacao.casos.mudar_aprovacao_automatica().executar(ligada=True)


def test_ligada_o_despejo_entra_na_revisao_e_o_duvidoso_fica_com_o_motivo() -> None:
    aplicacao = AplicacaoEmMemoria()
    _ligar(aplicacao)

    despejo = _chamar(
        aplicacao,
        "registrar_despejo",
        texto="aula de heap",
        conceitos_novos=[
            {
                "nome": "Heap",
                "cards": [
                    {"frente": "O que é um heap?", "verso": "Uma árvore."},
                    {"frente": "Custo de achar o menor?", "verso": "O(1).", "duvidoso": True},
                ],
            }
        ],
    )

    certo, duvidoso = despejo["card_ids"]
    assert despejo["entraram_na_revisao"] == [certo]
    [retido] = despejo["retidos"]
    assert retido["card_id"] == duvidoso
    assert "duvidoso" in retido["motivo"]
    [proposta] = _chamar(aplicacao, "listar_propostas")["propostas"]
    assert [card["retido_por"] for card in proposta["cards"]] == [retido["motivo"]]
    resumo = _chamar(aplicacao, "resumo_de_estudo")
    assert resumo["entraram_no_periodo"] == {
        "pela_politica": 1,
        "pelo_rafael": 0,
        "pela_conferencia": 0,
    }


def test_desligada_nada_entra_pelo_assistente() -> None:
    despejo = _despejar(AplicacaoEmMemoria())

    assert (despejo["entraram_na_revisao"], despejo["retidos"]) == ([], [])


def test_nenhuma_ferramenta_liga_ou_aprova() -> None:
    nomes = {f["name"] for f in json.loads(esquema_mcp_em_texto())["ferramentas"]}

    for proibido in ("aprov", "ligar", "descart", "suspend", "corrig", "automa", "respond"):
        assert not [nome for nome in nomes if proibido in nome], proibido


def test_com_a_conferencia_o_assistente_sabe_que_o_card_ainda_nao_entrou() -> None:
    aplicacao = AplicacaoEmMemoria()
    aplicacao.casos.mudar_aprovacao_automatica().executar(ligada=True, conferencia=True)

    despejo = _chamar(
        aplicacao,
        "registrar_despejo",
        texto="404 é não encontrado.",
        conceitos_novos=[
            {"nome": "Status HTTP", "cards": [{"frente": "404 é?", "verso": "Não encontrado."}]}
        ],
        modelo="GPT Sol",
    )

    [card_id] = despejo["card_ids"]
    assert despejo["entraram_na_revisao"] == []
    assert despejo["aguardando_conferencia"] == [card_id]
    [para_conferir] = aplicacao.casos.listar_para_conferir().executar()
    assert para_conferir.modelo_declarado == "GPT Sol"


# ------------------------------------------------------------------ tipos de card (ADR 0056)

MULTIPLA = {
    "frente": "Qual estrutura tem a propriedade de heap?",
    "verso": "A árvore binária completa.",
    "tipo": "multipla_escolha",
    "alternativas": ["Árvore binária", "Fila", "Pilha"],
    "correta": 0,
}
TERMO = {
    "frente": "Idempotência",
    "verso": "Repetir a operação não muda o resultado.",
    "tipo": "termo",
    "como_funciona": "Uma chave evita aplicar duas vezes.",
    "onde_aparece": "Pagamentos.",
}


def test_o_assistente_ensina_os_tipos_de_card_no_esquema() -> None:
    ferramentas = json.loads(esquema_mcp_em_texto())["ferramentas"]
    propor = next(f for f in ferramentas if f["name"] == "propor_cards")
    campos = propor["inputSchema"]["$defs"]["CardIn"]["properties"]

    assert set(campos["tipo"]["enum"]) == {"pergunta_resposta", "multipla_escolha", "termo"}
    assert "nunca copie de lista, simulado ou prova" in campos["tipo"]["description"]
    assert {"alternativas", "correta", "como_funciona", "onde_aparece"} <= set(campos)


def test_propor_cards_aceita_multipla_escolha_e_termo_e_a_aprovacao_os_mostra() -> None:
    aplicacao = AplicacaoEmMemoria()
    conceito_id = _despejar(aplicacao)["conceitos_criados"][0]

    propostos = _chamar(aplicacao, "propor_cards", conceito_id=conceito_id, cards=[MULTIPLA, TERMO])

    assert len(propostos["card_ids"]) == 2
    cards = aplicacao.cliente().get("/api/cards", params={"situacao": "proposto"}).json()
    por_tipo = {card["tipo"]: card for card in cards}
    assert por_tipo["multipla_escolha"]["detalhes"]["alternativas"] == MULTIPLA["alternativas"]
    assert por_tipo["multipla_escolha"]["detalhes"]["correta"] == 0
    assert por_tipo["termo"]["detalhes"]["onde_aparece"] == "Pagamentos."
    assert por_tipo["pergunta_resposta"]["detalhes"]["alternativas"] is None


def test_registrar_despejo_aceita_card_de_termo() -> None:
    aplicacao = AplicacaoEmMemoria()

    despejo = _chamar(
        aplicacao,
        "registrar_despejo",
        texto="aula de mensageria",
        conceitos_novos=[{"nome": "Idempotência", "area": "Mensageria", "cards": [TERMO]}],
    )

    assert len(despejo["card_ids"]) == 1
    [card] = aplicacao.cliente().get("/api/cards", params={"situacao": "proposto"}).json()
    assert card["tipo"] == "termo"


def test_multipla_escolha_sem_a_certa_e_recusada_e_nada_e_criado() -> None:
    aplicacao = AplicacaoEmMemoria()
    conceito_id = _despejar(aplicacao)["conceitos_criados"][0]
    sem_certa = {k: v for k, v in MULTIPLA.items() if k != "correta"}

    erro = _erro(aplicacao, "propor_cards", conceito_id=conceito_id, cards=[TERMO, sem_certa])

    assert "posição da alternativa certa" in erro
    antes = aplicacao.cliente().get("/api/cards", params={"situacao": "proposto"}).json()
    assert [card["tipo"] for card in antes] == ["pergunta_resposta"]


def test_o_rafael_edita_e_corrige_os_campos_do_tipo_pela_api() -> None:
    aplicacao = AplicacaoEmMemoria()
    conceito_id = _despejar(aplicacao)["conceitos_criados"][0]
    [multipla] = _chamar(aplicacao, "propor_cards", conceito_id=conceito_id, cards=[MULTIPLA])[
        "card_ids"
    ]
    cliente = aplicacao.cliente()

    editou = cliente.put(
        f"/api/cards/{multipla}",
        json={
            "frente": "Enunciado novo?",
            "verso": "Explicação nova.",
            "detalhes": {"alternativas": ["a", "b", "c", "d"], "correta": 3},
        },
    )
    recusou = cliente.put(
        f"/api/cards/{multipla}",
        json={"frente": "p", "verso": "r", "detalhes": {"alternativas": ["a"], "correta": 0}},
    )
    so_texto = cliente.put(f"/api/cards/{multipla}", json={"frente": "Só o texto?", "verso": "v"})

    assert (editou.status_code, recusou.status_code, so_texto.status_code) == (204, 422, 204)
    cards = cliente.get("/api/cards", params={"situacao": "proposto"}).json()
    card = next(c for c in cards if c["id"] == multipla)
    assert card["frente"] == "Só o texto?"
    assert card["detalhes"]["alternativas"] == ["a", "b", "c", "d"]
    assert card["detalhes"]["correta"] == 3


def test_registrar_curso_entra_direto_e_aparece_na_pwa() -> None:
    aplicacao = AplicacaoEmMemoria()
    material = {"titulo": "RFC 9110", "tipo": "artigo", "endereco": "https://www.rfc-editor.org/x"}

    registro = _chamar(
        aplicacao,
        "registrar_curso",
        nome="Redes",
        origem="autoral",
        modulos=[{"nome": "HTTP", "materiais": [material]}],
    )

    assert registro["desfecho"] == "criado"
    [curso] = aplicacao.cliente().get("/api/cursos").json()
    assert curso["modulos"][0]["materiais"][0]["titulo"] == "RFC 9110"
    assert _chamar(aplicacao, "consultar_cursos")["cursos"][0]["nome"] == "Redes"


def test_registrar_curso_recusa_endereco_que_nao_e_da_web() -> None:
    material = {"titulo": "x", "tipo": "outro", "endereco": "javascript:alert(1)"}

    texto = _erro(
        AplicacaoEmMemoria(),
        "registrar_curso",
        nome="Redes",
        origem="autoral",
        modulos=[{"nome": "HTTP", "materiais": [material]}],
    )

    assert "http://" in texto


def test_o_assistente_liga_prerequisitos_e_nao_recria_o_que_ele_tirou() -> None:
    aplicacao = AplicacaoEmMemoria()
    casos = aplicacao.casos
    heap = casos.propor_conceito().executar(nome="Heap")
    arvore = casos.propor_conceito().executar(nome="Árvore binária")
    par = {"conceito_id": str(heap), "prerequisito_id": str(arvore)}
    inverso = {"conceito_id": str(arvore), "prerequisito_id": str(heap)}

    primeiro = _chamar(aplicacao, "registrar_prerequisitos", ligacoes=[par, inverso])
    cliente = aplicacao.cliente()
    cliente.post(f"/api/conceitos/{heap}/prerequisitos/{arvore}/remover")
    depois = _chamar(aplicacao, "registrar_prerequisitos", ligacoes=[par])

    assert [f["desfecho"] for f in primeiro["ligacoes"]] == ["ligado", "fecharia_ciclo"]
    assert depois["ligacoes"][0]["desfecho"] == "removido_por_ele"
    consulta = _chamar(aplicacao, "consultar_prerequisitos")
    assert consulta["ligados"] == []
    [tirado] = consulta["tirados_por_ele"]
    assert (tirado["conceito"]["nome"], tirado["precisa_de"]["nome"]) == ("Heap", "Árvore binária")
