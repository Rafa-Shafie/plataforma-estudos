"""O servidor MCP: a segunda porta de entrada, para o ChatGPT e o Claude (ADR 0010 e 0027).

Raiz de composição, como `api.py`: junta as ferramentas dos contextos sobre a mesma fonte de
transações das rotas REST. Roda dentro da própria API, em `/mcp`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from typing import Any, Protocol

import anyio
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from starlette.responses import Response
from starlette.routing import BaseRoute, Route
from starlette.types import ASGIApp, Receive, Scope, Send

from estudos.compartilhado.erros import ErroDeAplicacao, ErroDeDominio
from estudos.conhecimento.adaptadores.entrada import mcp as mcp_de_conhecimento
from estudos.conhecimento.adaptadores.entrada import mcp_de_prerequisitos
from estudos.conhecimento.adaptadores.entrada.mcp import CasosDeUsoDeAprendizadoNoMcp
from estudos.conhecimento.adaptadores.entrada.mcp_de_prerequisitos import (
    CasosDeUsoDePrerequisitosNoMcp,
)
from estudos.curriculo.adaptadores.entrada import mcp as mcp_de_curriculo
from estudos.curriculo.adaptadores.entrada.mcp import CasosDeUsoDeCurriculoNoMcp
from estudos.ingestao.adaptadores.entrada import mcp as mcp_de_ingestao
from estudos.ingestao.adaptadores.entrada.mcp import CasosDeUsoDeIngestaoNoMcp
from estudos.plataforma.acesso import CAMINHO_DO_MCP
from estudos.pratica.adaptadores.entrada import mcp as mcp_de_pratica
from estudos.pratica.adaptadores.entrada import mcp_de_duvidas, mcp_de_leitura, mcp_de_tentativas
from estudos.pratica.adaptadores.entrada.mcp import CasosDeUsoDePraticaNoMcp
from estudos.pratica.adaptadores.entrada.mcp_de_duvidas import CasosDeUsoDeDuvidasNoMcp
from estudos.pratica.adaptadores.entrada.mcp_de_leitura import CasosDeUsoDeLeituraNoMcp
from estudos.pratica.adaptadores.entrada.mcp_de_tentativas import CasosDeUsoDeTentativasNoMcp

INSTRUCOES = (
    "Plataforma de estudos do Rafael, baseada em recuperação de memória. "
    "Você propõe. Se o Rafael ligou a aprovação automática na PWA, o que passa nas conferências "
    "entra direto na revisão; o resto espera por ele. Com a conferência ligada, o que passaria "
    "direto espera antes um segundo modelo. Você não aprova, edita, descarta, suspende, confere "
    "nem liga a automação. "
    "Card é só para o que o Rafael já estudou. O que ele ainda não estudou (apareceu num "
    "projeto, curso, livro ou conversa) vai para a fila de aprendizado com "
    "registrar_na_fila_de_aprendizado, sem card; antes, use consultar_fila_de_aprendizado. "
    "Pergunta de entendimento que ficou em aberto vai para o diário com registrar_duvida, só "
    "quando ele disser que ficou com a dúvida; só ele a resolve. "
    "Resultado de lista, simulado ou prova vai para registrar_tentativa, sem enunciado; só "
    "conta depois que ele confirmar. "
    "Quando ele pedir para montar um curso ou disciplina, use consultar_cursos e depois "
    "registrar_curso: entra direto, só acrescenta e não cria card. "
    "Antes de propor, use consultar_conceitos para não repetir. "
    "Quando um conceito depender de outro para ser entendido, ligue com registrar_prerequisitos; "
    "antes, use consultar_prerequisitos. "
    "Conceito novo só entra por registrar_despejo; para um que já existe, use propor_cards. "
    "Nunca guarde enunciado de prova, lista ou simulado, nem dado pessoal. "
    "Para saber o que há para revisar e o que foi feito, use consultar_revisoes, "
    "consultar_historico, resumo_de_estudo e consultar_despejos: só leem. "
    "Não calcule nota, domínio nem plano de estudo: isso é da plataforma."
)


class CasosDeUsoDoMcp(
    CasosDeUsoDeAprendizadoNoMcp,
    CasosDeUsoDePraticaNoMcp,
    CasosDeUsoDeLeituraNoMcp,
    CasosDeUsoDeDuvidasNoMcp,
    CasosDeUsoDeTentativasNoMcp,
    CasosDeUsoDeIngestaoNoMcp,
    CasosDeUsoDeCurriculoNoMcp,
    CasosDeUsoDePrerequisitosNoMcp,
    Protocol,
):
    """Tudo o que as ferramentas dos contextos chamam."""


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDoMcp]]


def criar_servidor_mcp(transacao: Transacao) -> MCPServer[Any]:
    servidor: MCPServer[Any] = MCPServer(
        "plataforma-de-estudos",
        title="Plataforma de Estudos",
        instructions=INSTRUCOES,
        log_level="WARNING",
    )
    com_erros_legiveis = _regras_como_erro_da_ferramenta(transacao)
    mcp_de_conhecimento.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_pratica.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_leitura.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_duvidas.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_tentativas.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_ingestao.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_curriculo.registrar_ferramentas(servidor, com_erros_legiveis)
    mcp_de_prerequisitos.registrar_ferramentas(servidor, com_erros_legiveis)
    return servidor


class _SemEscuta:
    """Recusa o `GET` do MCP, que abre uma conexão só para esperar avisos do servidor.

    O Sabiá nunca manda aviso por ela, e na nuvem uma conexão aberta gasta a cota gratuita
    (ADR 0065). O protocolo prevê esta resposta: o assistente segue só com `POST`.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] in {"GET", "HEAD"}:
            await Response(status_code=405, headers={"Allow": "POST"})(scope, receive, send)
            return
        await self._app(scope, receive, send)


def rotas_do_mcp(servidor: MCPServer[Any], *, sem_escuta: bool = False) -> Sequence[BaseRoute]:
    """A rota `/mcp` (Streamable HTTP). Quem a usa precisa rodar `servidor.session_manager`."""
    rotas = servidor.streamable_http_app(
        streamable_http_path=CAMINHO_DO_MCP,
        # Sem sessão guardada no servidor: reiniciar o notebook não derruba o conector.
        stateless_http=True,
        json_response=True,
        # Host e Origin são conferidos por `SoEntraComLogin`, na frente de tudo (ADR 0028).
        # A conferência do SDK só aceitaria o endereço local e recusaria o público.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    ).routes
    if not sem_escuta:
        return rotas
    return [
        Route(rota.path, endpoint=_SemEscuta(rota.endpoint)) if isinstance(rota, Route) else rota
        for rota in rotas
    ]


def esquema_mcp_em_texto() -> str:
    """O que o assistente enxerga, no formato versionado em `docs/api/mcp.json` (ADR 0027)."""
    ferramentas = anyio.run(criar_servidor_mcp(_sem_banco).list_tools)
    esquema = {
        "instrucoes": INSTRUCOES,
        "ferramentas": [
            f.model_dump(mode="json", by_alias=True, exclude_none=True) for f in ferramentas
        ],
    }
    return json.dumps(esquema, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def _sem_banco() -> AbstractContextManager[CasosDeUsoDoMcp]:
    raise RuntimeError("Este servidor foi montado só para gerar o esquema das ferramentas.")


def _regras_como_erro_da_ferramenta(transacao: Transacao) -> Transacao:
    """Regra violada vira texto que o assistente lê; o resto o SDK esconde atrás de um genérico."""

    @contextmanager
    def abrir() -> Iterator[CasosDeUsoDoMcp]:
        try:
            with transacao() as casos:
                yield casos
        except (ErroDeDominio, ErroDeAplicacao) as erro:
            raise ToolError(str(erro)) from erro

    return abrir
