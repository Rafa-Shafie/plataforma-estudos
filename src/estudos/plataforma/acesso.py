"""Quem entra: o login do Cloudflare Access, conferido pelo próprio servidor (ADR 0028).

- **Pedido local** (do próprio notebook) entra sem login, como na ADR 0023. Como o
  `cloudflared` também roda no notebook, o IP não basta: só é local o pedido que vem do
  computador, pede um endereço local e não passou por proxy nenhum. Se o navegador disser de
  que página o pedido saiu (`Origin`), ela também precisa ser local: um site aberto no mesmo
  computador não usa o servidor sem login.
- **Todo o resto é público** e precisa do comprovante (JWT) que o Access assina: o do MCP só
  abre `/mcp`, no endereço do MCP; o das rotinas só abre as rotas delas, no endereço delas; o do
  Painel só lê a contagem por dia, no endereço da PWA (ADR 0066); o da PWA abre o resto, lá.
- **Na nuvem não existe pedido local** (ADR 0065). Quem chega lá é o Worker do Cloudflare, que diz
  num cabeçalho qual endereço público a pessoa pediu. O cabeçalho não dá acesso a nada: cada
  porta continua exigindo o comprovante assinado para ela.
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

from estudos.plataforma.configuracao import AplicacaoDoAccess, ConfiguracaoDoAccess

CABECALHO_DO_COMPROVANTE = "cf-access-jwt-assertion"
CABECALHO_DO_ENDERECO = "x-sabia-endereco"
CAMINHO_DO_MCP = "/mcp"
# A contagem de revisões por dia: só a credencial do Painel abre, e ela não abre mais nada.
CAMINHO_DO_PAINEL = "/api/integracoes/painel/dias"
# Só o que a conferência e o lembrete usam: a credencial de uma máquina não aprova nem revisa.
ROTAS_DAS_ROTINAS = frozenset(
    {
        ("GET", "/api/conferencia"),
        ("POST", "/api/conferencia"),
        ("POST", "/api/lembrete/enviar"),
    }
)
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

    def motivo_da_recusa(
        self, *, host: str, metodo: str, caminho: str, comprovante: str
    ) -> str | None:
        """`None` deixa entrar. O texto devolvido é para o log, nunca para quem pediu."""
        aplicacao = self._porta(host.lower().removesuffix(":443"), metodo, caminho)
        if aplicacao is None:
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

    def _porta(self, endereco: str, metodo: str, caminho: str) -> AplicacaoDoAccess | None:
        """A aplicação do Access que guarda este caminho neste endereço."""
        rotinas = self._configuracao.rotinas
        if rotinas is not None and endereco == rotinas.endereco:
            return rotinas if (metodo, caminho) in ROTAS_DAS_ROTINAS else None
        if caminho == CAMINHO_DO_PAINEL:
            painel = self._configuracao.painel
            if painel is None or metodo != "GET" or endereco != painel.endereco:
                return None
            return painel
        do_mcp = caminho == CAMINHO_DO_MCP or caminho.startswith(f"{CAMINHO_DO_MCP}/")
        aplicacao = self._configuracao.mcp if do_mcp else self._configuracao.pwa
        return aplicacao if endereco == aplicacao.endereco else None


class SoEntraComLogin:
    """Middleware ASGI: fica na frente de tudo (API, PWA e MCP)."""

    def __init__(self, app: ASGIApp, porteiro: Porteiro | None, na_nuvem: bool = False) -> None:
        self.app = app
        self._porteiro = porteiro
        self._na_nuvem = na_nuvem

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # `lifespan` é o aviso de liga e desliga do servidor, não um pedido.
        if scope["type"] == "lifespan" or (not self._na_nuvem and _e_local(scope)):
            await self.app(scope, receive, send)
            return

        # Numa thread à parte: buscar as chaves usa a rede e travaria os outros pedidos.
        motivo = await run_in_threadpool(self._motivo_da_recusa, scope)
        if motivo is None:
            await self.app(scope, receive, send)
            return

        _log.warning(
            "Pedido de fora recusado (host %r, caminho %r): %s",
            self._endereco_pedido(scope),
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
            host=self._endereco_pedido(scope),
            metodo=scope.get("method", ""),
            caminho=scope["path"],
            comprovante=cabecalhos.get(CABECALHO_DO_COMPROVANTE, ""),
        )

    def _endereco_pedido(self, scope: Scope) -> str:
        cabecalhos = Headers(scope=scope)
        if not self._na_nuvem:
            return cabecalhos.get("host", "")
        # O `Host` lá é o endereço interno do Google. Repetido, o cabeçalho não vale.
        enderecos = cabecalhos.getlist(CABECALHO_DO_ENDERECO)
        return enderecos[0] if len(enderecos) == 1 else ""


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
