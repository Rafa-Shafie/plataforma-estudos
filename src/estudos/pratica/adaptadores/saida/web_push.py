"""O aviso pelo Web Push (ADR 0055): cifra para o aparelho e entrega ao serviço do navegador.

A cifra é a da RFC 8291 (conteúdo `aes128gcm`, da RFC 8188) e a identificação do servidor é a
VAPID (RFC 8292). O serviço de avisos (no iPhone, o da Apple) repassa o aviso sem conseguir
lê-lo. O endereço do aparelho não vai para o registro: quem o tem consegue mandar avisos.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import ssl
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import urlsplit

import jwt
import truststore
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from estudos.compartilhado.relogio import Relogio
from estudos.pratica.aplicacao.portas import ResultadoDoEnvio
from estudos.pratica.dominio.lembrete import Aviso, InscricaoDeAviso

SEGUNDOS_DE_ESPERA = 10.0
# Se o aparelho estiver sem rede, o serviço guarda o aviso por até este tempo.
VALIDADE_DO_AVISO_EM_SEGUNDOS = 4 * 60 * 60
VALIDADE_DA_IDENTIFICACAO_EM_SEGUNDOS = 12 * 60 * 60
_TAMANHO_DO_REGISTRO = 4096

_log = logging.getLogger("uvicorn.error")

Abridor = Callable[[str, Mapping[str, str], bytes], int]
"""Faz o POST e devolve o código HTTP. Levanta `OSError` se nem chegou a responder."""


class ChaveDoLembreteInvalida(ValueError):
    """A chave do servidor não está no formato esperado. Não repete o valor."""


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    # Um redirecionamento levaria o pedido para fora dos serviços de aviso conhecidos.
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def contexto_de_confianca() -> ssl.SSLContext:
    """Quem vale como autoridade é o sistema operacional, não a lista que o Python lê do disco.

    No Windows essa lista não traz toda autoridade (a da Apple falta): o Python recusava o
    serviço de avisos com "unable to get local issuer certificate". O sistema completa a
    lista sozinho, como faz para o navegador.
    """
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def _abridor() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(
        _SemRedirecionar, urllib.request.HTTPSHandler(context=contexto_de_confianca())
    )


def abrir_endereco(endereco: str, cabecalhos: Mapping[str, str], corpo: bytes) -> int:
    if not endereco.startswith("https://"):
        raise OSError("o serviço de avisos precisa ser https")
    pedido = urllib.request.Request(endereco, data=corpo, headers=dict(cabecalhos), method="POST")
    abridor = _abridor()
    try:
        with abridor.open(pedido, timeout=SEGUNDOS_DE_ESPERA) as resposta:
            return int(resposta.status)
    except urllib.error.HTTPError as erro:
        return int(erro.code)


def gerar_chave_privada() -> str:
    """Uma chave nova do servidor, no formato que o arquivo de configuração guarda."""
    numero = ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value
    return _para_base64(numero.to_bytes(32, "big"))


def ler_chave_privada(texto: str) -> ec.EllipticCurvePrivateKey:
    try:
        bruto = _de_base64(texto)
        if len(bruto) != 32:
            raise ValueError
        return ec.derive_private_key(int.from_bytes(bruto, "big"), ec.SECP256R1())
    except ValueError:
        raise ChaveDoLembreteInvalida("A chave do lembrete não é válida.") from None


def cifrar(
    mensagem: bytes,
    *,
    chave_do_aparelho: str,
    segredo_do_aparelho: str,
    chave_efemera: ec.EllipticCurvePrivateKey,
    sal: bytes,
) -> bytes:
    """O corpo do aviso, que só o aparelho consegue abrir (RFC 8291).

    `chave_efemera` e `sal` são novos a cada aviso; vêm de fora para o teste da norma.
    """
    publica_do_aparelho = _de_base64(chave_do_aparelho)
    publica_efemera = _ponto(chave_efemera.public_key())
    segredo_comum = chave_efemera.exchange(
        ec.ECDH(),
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), publica_do_aparelho),
    )
    material = _derivar(
        segredo_comum,
        sal=_de_base64(segredo_do_aparelho),
        info=b"WebPush: info\x00" + publica_do_aparelho + publica_efemera,
        tamanho=32,
    )
    chave = _derivar(material, sal=sal, info=b"Content-Encoding: aes128gcm\x00", tamanho=16)
    numero_unico = _derivar(material, sal=sal, info=b"Content-Encoding: nonce\x00", tamanho=12)
    # O byte 2 marca o último (e único) registro.
    cifrado = AESGCM(chave).encrypt(numero_unico, mensagem + b"\x02", None)
    cabecalho = (
        sal
        + _TAMANHO_DO_REGISTRO.to_bytes(4, "big")
        + bytes([len(publica_efemera)])
        + publica_efemera
    )
    return cabecalho + cifrado


class EnviadorWebPush:
    """Cumpre a porta `EnviadorDeAvisos`."""

    def __init__(
        self,
        *,
        chave_privada: str,
        contato: str,
        relogio: Relogio,
        abrir: Abridor = abrir_endereco,
    ) -> None:
        self._chave = ler_chave_privada(chave_privada)
        self._contato = contato
        self._relogio = relogio
        self._abrir = abrir

    @property
    def chave_publica(self) -> str:
        return _para_base64(_ponto(self._chave.public_key()))

    def enviar(self, inscricao: InscricaoDeAviso, aviso: Aviso) -> ResultadoDoEnvio:
        texto = json.dumps({"titulo": aviso.titulo, "corpo": aviso.corpo}, ensure_ascii=False)
        try:
            corpo = cifrar(
                texto.encode("utf-8"),
                chave_do_aparelho=inscricao.chave_publica,
                segredo_do_aparelho=inscricao.segredo,
                chave_efemera=ec.generate_private_key(ec.SECP256R1()),
                sal=os.urandom(16),
            )
            codigo = self._abrir(inscricao.endereco, self._cabecalhos(inscricao.endereco), corpo)
        except (OSError, ValueError) as erro:
            _log.warning("o aviso não saiu (%s)", type(erro).__name__)
            return ResultadoDoEnvio.FALHOU
        if codigo in (200, 201, 202):
            return ResultadoDoEnvio.ENTREGUE
        if codigo in (404, 410):
            return ResultadoDoEnvio.EXPIRADA
        _log.warning("o serviço de avisos respondeu %d", codigo)
        return ResultadoDoEnvio.FALHOU

    def _cabecalhos(self, endereco: str) -> dict[str, str]:
        partes = urlsplit(endereco)
        identificacao = jwt.encode(
            {
                "aud": f"{partes.scheme}://{partes.netloc}",
                "exp": int(self._relogio.agora().timestamp())
                + VALIDADE_DA_IDENTIFICACAO_EM_SEGUNDOS,
                "sub": self._contato,
            },
            self._chave.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ),
            algorithm="ES256",
        )
        return {
            "Authorization": f"vapid t={identificacao}, k={self.chave_publica}",
            "Content-Encoding": "aes128gcm",
            "Content-Type": "application/octet-stream",
            "TTL": str(VALIDADE_DO_AVISO_EM_SEGUNDOS),
            "Urgency": "normal",
        }


class SemEnvio:
    """Quando o servidor não tem chave nem endereço público: o lembrete fica indisponível."""

    chave_publica: str | None = None

    def enviar(self, inscricao: InscricaoDeAviso, aviso: Aviso) -> ResultadoDoEnvio:
        return ResultadoDoEnvio.FALHOU


def _derivar(material: bytes, *, sal: bytes, info: bytes, tamanho: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=tamanho, salt=sal, info=info).derive(material)


def _ponto(chave: ec.EllipticCurvePublicKey) -> bytes:
    return chave.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )


def _para_base64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _de_base64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))
