"""A aplicação FastAPI: junta as rotas dos contextos e traduz erros de regra em respostas.

Esta é a raiz de composição da API. As rotas moram em `adaptadores/entrada` de cada contexto;
aqui elas ganham o prefixo `/api`, a transação por requisição e o formato único de erro.
O MCP roda no mesmo programa, em `/mcp`, e na frente de tudo fica o login (ADR 0028).
"""

from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import AbstractContextManager, asynccontextmanager
from pathlib import Path
from typing import Literal, Protocol

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.responses import Response
from starlette.types import Scope

from estudos.avaliacao.adaptadores.entrada import rest as rest_de_avaliacao
from estudos.avaliacao.adaptadores.entrada.rest import CasosDeUsoDeAvaliacao
from estudos.conhecimento.adaptadores.entrada import rest as rest_de_conhecimento
from estudos.conhecimento.adaptadores.entrada.rest import CasosDeUsoDeConhecimento
from estudos.curriculo.adaptadores.entrada import rest as rest_de_curriculo
from estudos.curriculo.adaptadores.entrada.rest import CasosDeUsoDeCurriculo
from estudos.plataforma.acesso import Porteiro, SoEntraComLogin
from estudos.plataforma.aviso import (
    VARIAVEL_DO_AVISO_DO_SERVIDOR,
    endereco_do_aviso,
    enviar_sinal,
)
from estudos.plataforma.composicao import montar_aplicacao
from estudos.plataforma.configuracao import Configuracao
from estudos.plataforma.servidor_mcp import CasosDeUsoDoMcp, criar_servidor_mcp, rotas_do_mcp
from estudos.pratica.adaptadores.entrada import rest as rest_de_pratica
from estudos.pratica.adaptadores.entrada import (
    rest_de_duvidas,
    rest_de_lembrete,
    rest_de_tentativas,
    rest_do_painel,
)
from estudos.pratica.adaptadores.entrada.rest import CasosDeUsoDePratica
from estudos.pratica.adaptadores.entrada.rest_de_duvidas import CasosDeUsoDeDuvidas
from estudos.pratica.adaptadores.entrada.rest_de_lembrete import CasosDeUsoDeLembrete
from estudos.pratica.adaptadores.entrada.rest_de_tentativas import CasosDeUsoDeTentativas

PREFIXO = "/api"


class CasosDeUsoDaApi(
    CasosDeUsoDeConhecimento,
    CasosDeUsoDePratica,
    CasosDeUsoDeDuvidas,
    CasosDeUsoDeTentativas,
    CasosDeUsoDeLembrete,
    CasosDeUsoDeAvaliacao,
    CasosDeUsoDeCurriculo,
    CasosDeUsoDoMcp,
    rest_do_painel.CasosDeUsoDoPainel,
    Protocol,
):
    """Tudo o que as rotas REST e as ferramentas MCP chamam."""


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDaApi]]

_log = logging.getLogger("uvicorn.error")


class ErroOut(BaseModel):
    """Corpo de toda resposta de erro: o nome da regra violada e o texto para o Rafael."""

    erro: str
    mensagem: str


class SaudeOut(BaseModel):
    status: Literal["ok"]


def criar_app(
    transacao: Transacao,
    *,
    pasta_do_front: Path | None = None,
    porteiro: Porteiro | None = None,
    na_nuvem: bool = False,
    ao_fim_do_lembrete: Callable[[], None] | None = None,
) -> FastAPI:
    """Monta a API sobre uma fonte de transações (o Postgres de verdade, ou fakes nos testes).

    Com `pasta_do_front` (o `web/dist` compilado), a própria API entrega a PWA na raiz, para
    continuar com um processo só em produção (ADR 0017 e ADR 0024).

    Sem `porteiro`, só entra o que vem do próprio computador: o resto é recusado (ADR 0028).
    `na_nuvem`, nem isso: todo pedido precisa do login (ADR 0065).

    `ao_fim_do_lembrete` roda depois de cada rodada do lembrete que deu certo.
    """
    servidor_mcp = criar_servidor_mcp(transacao)
    mcp = rotas_do_mcp(servidor_mcp, sem_escuta=na_nuvem)

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        async with servidor_mcp.session_manager.run():
            yield

    app = FastAPI(
        lifespan=ciclo_de_vida,
        title="Plataforma de Estudos",
        version="0.0.0",
        generate_unique_id_function=_id_da_operacao,
        responses={
            404: {"model": ErroOut},
            409: {"model": ErroOut},
            422: {"model": ErroOut},
        },
    )

    app.add_middleware(SoEntraComLogin, porteiro=porteiro, na_nuvem=na_nuvem)

    api = APIRouter(prefix=PREFIXO)
    api.include_router(rest_de_conhecimento.criar_router(transacao))
    api.include_router(rest_de_pratica.criar_router(transacao))
    api.include_router(rest_de_duvidas.criar_router(transacao))
    api.include_router(rest_de_tentativas.criar_router(transacao))
    api.include_router(
        rest_de_lembrete.criar_router(transacao, ao_fim_da_rodada=ao_fim_do_lembrete)
    )
    api.include_router(rest_de_avaliacao.criar_router(transacao))
    api.include_router(rest_de_curriculo.criar_router(transacao))
    api.include_router(rest_do_painel.criar_router(transacao))

    @api.get("/saude", tags=["Plataforma"])
    def verificar_saude() -> SaudeOut:
        """A API está de pé. Não toca o banco."""
        return SaudeOut(status="ok")

    app.include_router(api)
    app.router.routes.extend(mcp)

    erros_http: Mapping[type[Exception], int] = {
        **rest_de_conhecimento.ERROS_HTTP,
        **rest_de_pratica.ERROS_HTTP,
        **rest_de_curriculo.ERROS_HTTP,
        **rest_do_painel.ERROS_HTTP,
    }
    for classe, status in erros_http.items():
        app.add_exception_handler(classe, _tratador_de_regra(status))

    @app.exception_handler(RequestValidationError)
    def pedido_invalido(_: Request, erro: RequestValidationError) -> JSONResponse:
        return _resposta_de_erro(422, "pedido_invalido", _descrever(erro))

    # Por último: /api e /mcp já foram registrados e têm prioridade sobre os arquivos.
    if pasta_do_front is not None and (pasta_do_front / "index.html").is_file():
        app.mount("/", _ArquivosDaPwa(directory=pasta_do_front, html=True), name="pwa")

    return app


class _ArquivosDaPwa(StaticFiles):
    """Só o que tem o hash no nome (`assets/`) pode ficar guardado no caminho.

    O resto muda de conteúdo sem mudar de nome. Sem o cabeçalho, o Cloudflare guarda o `sw.js`
    por 2 horas, e o navegador continua no app antigo depois de uma atualização.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        resposta = await super().get_response(path, scope)
        if Path(path).parts[:1] != ("assets",):
            resposta.headers["Cache-Control"] = "private, no-cache"
        return resposta


def criar_app_do_ambiente() -> FastAPI:
    """Fábrica para o servidor: lê a configuração das variáveis `ESTUDOS_*` e liga ao banco."""
    configuracao = Configuracao.do_ambiente()
    aplicacao = montar_aplicacao(configuracao)
    porteiro = Porteiro(configuracao.access) if configuracao.access else None
    return criar_app(
        aplicacao.transacao,
        pasta_do_front=configuracao.pasta_do_front,
        porteiro=porteiro,
        na_nuvem=configuracao.na_nuvem,
        ao_fim_do_lembrete=_sinal_de_vida(os.environ) if configuracao.na_nuvem else None,
    )


def _sinal_de_vida(ambiente: Mapping[str, str]) -> Callable[[], None] | None:
    """Na nuvem, é a rodada do lembrete que avisa que está tudo de pé (ADR 0065).

    No notebook quem avisa é `scripts/avisar.py`: aqui, os dois mandariam o mesmo sinal.
    """
    endereco = endereco_do_aviso(ambiente, VARIAVEL_DO_AVISO_DO_SERVIDOR)
    if endereco is None:
        return None

    def avisar() -> None:
        if not enviar_sinal(endereco):
            _log.warning("o healthchecks.io não recebeu o sinal")

    return avisar


def esquema_openapi_em_texto() -> str:
    """O esquema OpenAPI no formato versionado em `docs/api/openapi.json` (ADR 0017)."""
    esquema = criar_app(_sem_banco).openapi()
    return json.dumps(esquema, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def _sem_banco() -> AbstractContextManager[CasosDeUsoDaApi]:
    raise RuntimeError("Esta aplicação foi montada só para gerar o esquema OpenAPI.")


def _id_da_operacao(rota: APIRoute) -> str:
    # O nome da função vira o nome da operação: o cliente TypeScript gerado fica legível.
    return rota.name


def _tratador_de_regra(status: int) -> Callable[[Request, Exception], JSONResponse]:
    def tratar(_: Request, erro: Exception) -> JSONResponse:
        return _resposta_de_erro(status, _nome_da_regra(erro), str(erro))

    return tratar


def _resposta_de_erro(status: int, erro: str, mensagem: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content=ErroOut(erro=erro, mensagem=mensagem).model_dump()
    )


def _nome_da_regra(erro: Exception) -> str:
    """`CardNaoEncontrado` vira `card_nao_encontrado`."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", type(erro).__name__).lower()


def _descrever(erro: RequestValidationError) -> str:
    partes: list[str] = []
    for problema in erro.errors():
        campo = ".".join(str(parte) for parte in problema["loc"][1:])
        partes.append(f"{campo}: {problema['msg']}" if campo else str(problema["msg"]))
    return "; ".join(partes)
