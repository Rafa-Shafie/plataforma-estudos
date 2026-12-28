"""Um Cloudflare Access de mentira: chaves geradas na hora, nunca as de verdade (ADR 0028)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from estudos.plataforma.acesso import Porteiro
from estudos.plataforma.configuracao import AplicacaoDoAccess, ConfiguracaoDoAccess

PWA = AplicacaoDoAccess(endereco="estudos.exemplo.com", aud="aud-da-pwa")
MCP = AplicacaoDoAccess(endereco="estudos-mcp.exemplo.com", aud="aud-do-mcp")
ROTINAS = AplicacaoDoAccess(endereco="estudos-rotinas.exemplo.com", aud="aud-das-rotinas")
PAINEL = AplicacaoDoAccess(endereco=PWA.endereco, aud="aud-do-painel")
CONFIGURACAO = ConfiguracaoDoAccess(
    equipe="equipe-de-teste.cloudflareaccess.com",
    pwa=PWA,
    mcp=MCP,
    rotinas=ROTINAS,
    painel=PAINEL,
)
KID = "chave-1"


def chave_nova() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def chaves_publicadas(chave: rsa.RSAPrivateKey) -> dict[str, Any]:
    """O que o endereço de chaves da equipe responde: a parte pública, com o `kid`."""
    return {"keys": [{**RSAAlgorithm.to_jwk(chave.public_key(), as_dict=True), "kid": KID}]}


class ChavesDeTeste(jwt.PyJWKClient):
    """O cliente de chaves de verdade, só que sem rede."""

    def __init__(self, chave: rsa.RSAPrivateKey) -> None:
        super().__init__(CONFIGURACAO.url_das_chaves)
        self._chave = chave

    def fetch_data(self) -> Any:
        return chaves_publicadas(self._chave)


class AccessDeTeste:
    def __init__(self) -> None:
        self.chave = chave_nova()
        self.porteiro = Porteiro(CONFIGURACAO, chaves=ChavesDeTeste(self.chave))

    def comprovante(
        self,
        aud: str,
        *,
        chave: rsa.RSAPrivateKey | None = None,
        kid: str = KID,
        sem: str | None = None,
        **mudancas: object,
    ) -> str:
        """Um JWT como o do Access: válido por 15 minutos, salvo o que o teste mudar."""
        agora = datetime.now(UTC)
        dados: dict[str, Any] = {
            "iss": CONFIGURACAO.emissor,
            "aud": [aud],
            "iat": agora,
            "exp": agora + timedelta(minutes=15),
            "type": "app",
            **mudancas,
        }
        if sem is not None:
            del dados[sem]
        return jwt.encode(dados, chave or self.chave, algorithm="RS256", headers={"kid": kid})
