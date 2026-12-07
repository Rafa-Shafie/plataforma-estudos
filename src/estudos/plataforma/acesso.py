"""Quem entra: o login do Cloudflare Access, conferido pelo próprio servidor (ADR 0028).

- **Pedido local** (do próprio notebook) entra sem login, como na ADR 0023. Como o
  `cloudflared` também roda no notebook, o IP não basta: só é local o pedido que vem do
  computador, pede um endereço local e não passou por proxy nenhum. Se o navegador disser de
  que página o pedido saiu (`Origin`), ela também precisa ser local: um site aberto no mesmo
  computador não usa o servidor sem login.
- **Todo o resto é público** e precisa do comprovante (JWT) que o Access assina: o do MCP só
  abre `/mcp`, no endereço do MCP; o da PWA abre o resto, no endereço da PWA.
- **Falha fechada:** sem configuração, sem as chaves da equipe ou na dúvida, recusa.
"""

from __future__ import annotations

import logging
import re

import jwt
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from estudos.plataforma.configuracao import ConfiguracaoDoAccess

CABECALHO_DO_COMPROVANTE = "cf-access-jwt-assertion"
CAMINHO_DO_MCP = "/mcp"
# O relógio do notebook pode estar alguns segundos fora do relógio do Cloudflare.
TOLERANCIA_DO_RELOGIO_EM_SEGUNDOS = 30
ESPERA_PELAS_CHAVES_EM_SEGUNDOS = 10

MENSAGEM_DE_RECUSA = "Este pedido não tem um login válido para esta parte da plataforma."

_ENDERECO_LOCAL = re.compile(r"(127\.0\.0\.1|localhost|\[::1\])(:\d+)?")
_ORIGEM_LOCAL = re.compile(rf"http://{_ENDERECO_LOCAL.pattern}")
_IPS_LOCAIS = frozenset({"127.0.0.1", "::1"})

_log = logging.getLogger("uvicorn.error")


class Porteiro:
    """Confere o comprovante de um pedido público."""

    def __init__(
        self, configuracao: ConfiguracaoDoAccess, *, chaves: jwt.PyJWKClient | None = None
    ) -> None:
        self._configuracao = configuracao
        # Busca as chaves publicadas pela equipe, escolhe pelo `kid` e guarda por 5 minutos.
        self._chaves = chaves or jwt.PyJWKClient(
            configuracao.url_das_chaves, timeout=ESPERA_PELAS_CHAVES_EM_SEGUNDOS
        )

    def motivo_da_recusa(self, *, host: str, caminho: str, comprovante: str) -> str | None:
        """`None` deixa entrar. O texto devolvido é para o log, nunca para quem pediu."""
        do_mcp = caminho == CAMINHO_DO_MCP or caminho.startswith(f"{CAMINHO_DO_MCP}/")
        aplicacao = self._configuracao.mcp if do_mcp else self._configuracao.pwa
        if host.lower().removesuffix(":443") != aplicacao.endereco:
            return "este endereço não atende este caminho"
        if not comprovante:
            return "sem o comprovante do Access"
        try:
            chave = self._chaves.get_signing_key_from_jwt(comprovante)
            jwt.decode(
                comprovante,
                chave,
                algorithms=["RS256"],
                audience=aplicacao.aud,
                issuer=self._configuracao.emissor,
                leeway=TOLERANCIA_DO_RELOGIO_EM_SEGUNDOS,
                options={"require": ["exp", "iss", "aud"]},
            )
        except (jwt.PyJWTError, ValueError) as erro:
            return f"comprovante não aceito ({type(erro).__name__})"
        return None


class SoEntraComLogin:
    """Middleware ASGI: fica na frente de tudo (API, PWA e MCP)."""

    def __init__(self, app: ASGIApp, porteiro: Porteiro | None) -> None:
        self.app = app
        self._porteiro = porteiro

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # `lifespan` é o aviso de liga e desliga do servidor, não um pedido.
        if scope["type"] == "lifespan" or _e_local(scope):
            await self.app(scope, receive, send)
            return

        # Numa thread à parte: buscar as chaves usa a rede e travaria os outros pedidos.
        motivo = await run_in_threadpool(self._motivo_da_recusa, scope)
        if motivo is None:
            await self.app(scope, receive, send)
            return

        _log.warning(
            "Pedido de fora recusado (host %r, caminho %r): %s",
            Headers(scope=scope).get("host", ""),
            scope["path"],
            motivo,
        )
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        resposta = JSONResponse(
            status_code=403, content={"erro": "acesso_negado", "mensagem": MENSAGEM_DE_RECUSA}
        )
        await resposta(scope, receive, send)

    def _motivo_da_recusa(self, scope: Scope) -> str | None:
        if self._porteiro is None:
            return "o login do Access não está configurado"
        cabecalhos = Headers(scope=scope)
        return self._porteiro.motivo_da_recusa(
            host=cabecalhos.get("host", ""),
            caminho=scope["path"],
            comprovante=cabecalhos.get(CABECALHO_DO_COMPROVANTE, ""),
        )


def _e_local(scope: Scope) -> bool:
    cliente = scope.get("client")
    cabecalhos = Headers(scope=scope)
    enderecos = cabecalhos.getlist("host")
    return (
        cliente is not None
        and cliente[0] in _IPS_LOCAIS
        and len(enderecos) == 1
        and _ENDERECO_LOCAL.fullmatch(enderecos[0].lower()) is not None
        and all(_ORIGEM_LOCAL.fullmatch(o.lower()) for o in cabecalhos.getlist("origin"))
        and not any(_posto_por_proxy(nome) for nome in cabecalhos)
    )


def _posto_por_proxy(cabecalho: str) -> bool:
    return cabecalho.startswith(("cf-", "x-forwarded-")) or cabecalho in {
        "cdn-loop",
        "forwarded",
        "x-real-ip",
    }
