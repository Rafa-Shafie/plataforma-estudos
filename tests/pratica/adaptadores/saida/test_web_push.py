"""O Web Push contra o exemplo da norma e contra um serviço de avisos de mentira."""

from __future__ import annotations

import base64
import json
import urllib.request
from collections.abc import Mapping
from datetime import UTC, datetime

import jwt
import pytest
import truststore
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from estudos.pratica.adaptadores.saida.web_push import (
    ChaveDoLembreteInvalida,
    EnviadorWebPush,
    _abridor,
    cifrar,
    gerar_chave_privada,
    ler_chave_privada,
)
from estudos.pratica.aplicacao.portas import ResultadoDoEnvio
from estudos.pratica.dominio.lembrete import Aviso, InscricaoDeAviso
from tests.fakes.comum import RelogioFixo

# O exemplo do apêndice A da RFC 8291. São valores públicos da norma, não segredos.
FRASE = b"When I grow up, I want to be a watermelon"
SEGREDO = "BTBZMqHH6r4Tts7J_aSIgg"
PRIVADA_DO_SERVIDOR = "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"
PRIVADA_DO_APARELHO = "q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94"
PUBLICA_DO_APARELHO = (
    "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
)
SAL = "DGv6ra1nlYgDCS1FRnbzlw"
CORPO_ESPERADO = (
    "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmY"
    "WAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQex"
    "SgSxsj_Qulcy4a-fN"
)

AGORA = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
ENDERECO = "https://web.push.apple.com/um-aparelho"
CONTATO = "https://estudos.exemplo.com"
APARELHO = InscricaoDeAviso(ENDERECO, PUBLICA_DO_APARELHO, SEGREDO)


def _de(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def _abrir_como_o_aparelho(corpo: bytes) -> bytes:
    """O que o iPhone faz para ler o aviso: o caminho contrário, com a chave privada dele."""

    def derivar(material: bytes, sal: bytes, info: bytes, tamanho: int) -> bytes:
        return HKDF(algorithm=hashes.SHA256(), length=tamanho, salt=sal, info=info).derive(material)

    sal, tamanho_da_chave = corpo[:16], corpo[20]
    efemera, cifrado = corpo[21 : 21 + tamanho_da_chave], corpo[21 + tamanho_da_chave :]
    comum = ler_chave_privada(PRIVADA_DO_APARELHO).exchange(
        ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), efemera)
    )
    info = b"WebPush: info\x00" + _de(PUBLICA_DO_APARELHO) + efemera
    material = derivar(comum, _de(SEGREDO), info, 32)
    chave = derivar(material, sal, b"Content-Encoding: aes128gcm\x00", 16)
    numero = derivar(material, sal, b"Content-Encoding: nonce\x00", 12)
    return AESGCM(chave).decrypt(numero, cifrado, None).removesuffix(b"\x02")


class Servico:
    """O serviço de avisos de mentira: guarda o pedido e responde com o código combinado."""

    def __init__(self, codigo: int = 201) -> None:
        self.codigo = codigo
        self.pedidos: list[tuple[str, Mapping[str, str], bytes]] = []

    def __call__(self, endereco: str, cabecalhos: Mapping[str, str], corpo: bytes) -> int:
        self.pedidos.append((endereco, cabecalhos, corpo))
        return self.codigo


def _enviador(servico: Servico, chave: str = PRIVADA_DO_SERVIDOR) -> EnviadorWebPush:
    return EnviadorWebPush(
        chave_privada=chave, contato=CONTATO, relogio=RelogioFixo(AGORA), abrir=servico
    )


def test_cifra_igual_ao_exemplo_da_norma() -> None:
    corpo = cifrar(
        FRASE,
        chave_do_aparelho=PUBLICA_DO_APARELHO,
        segredo_do_aparelho=SEGREDO,
        chave_efemera=ler_chave_privada(PRIVADA_DO_SERVIDOR),
        sal=_de(SAL),
    )

    assert corpo == _de(CORPO_ESPERADO)


def test_o_aparelho_le_o_que_foi_mandado_e_o_servico_nao() -> None:
    servico = Servico()

    resultado = _enviador(servico).enviar(APARELHO, Aviso("Sabiá", "8 cards para revisar"))

    assert resultado is ResultadoDoEnvio.ENTREGUE
    [(endereco, cabecalhos, corpo)] = servico.pedidos
    assert endereco == ENDERECO
    assert b"cards" not in corpo
    assert json.loads(_abrir_como_o_aparelho(corpo)) == {
        "titulo": "Sabiá",
        "corpo": "8 cards para revisar",
    }
    assert cabecalhos["Content-Encoding"] == "aes128gcm"
    assert int(cabecalhos["TTL"]) > 0


def test_o_servidor_se_identifica_com_a_chave_e_o_endereco_publico() -> None:
    servico = Servico()
    enviador = _enviador(servico)

    enviador.enviar(APARELHO, Aviso("Sabiá", "1 card para revisar"))

    autorizacao = servico.pedidos[0][1]["Authorization"]
    token, chave = autorizacao.removeprefix("vapid t=").split(", k=")
    assert chave == enviador.chave_publica
    publica = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), _de(chave))
    dados = jwt.decode(
        token,
        publica,
        algorithms=["ES256"],
        audience="https://web.push.apple.com",
        options={"verify_exp": False},
    )
    assert dados["sub"] == CONTATO
    assert dados["exp"] == int(AGORA.timestamp()) + 12 * 60 * 60


@pytest.mark.parametrize(
    ("codigo", "resultado"),
    [
        (201, ResultadoDoEnvio.ENTREGUE),
        (404, ResultadoDoEnvio.EXPIRADA),
        (410, ResultadoDoEnvio.EXPIRADA),
        (403, ResultadoDoEnvio.FALHOU),
        (500, ResultadoDoEnvio.FALHOU),
    ],
)
def test_o_codigo_do_servico_diz_o_que_aconteceu(codigo: int, resultado: ResultadoDoEnvio) -> None:
    assert _enviador(Servico(codigo)).enviar(APARELHO, Aviso("a", "b")) is resultado


def test_sem_rede_nao_derruba_e_o_registro_nao_mostra_o_endereco(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def sem_rede(endereco: str, cabecalhos: Mapping[str, str], corpo: bytes) -> int:
        raise OSError(f"não alcancei {endereco}")

    enviador = EnviadorWebPush(
        chave_privada=gerar_chave_privada(),
        contato=CONTATO,
        relogio=RelogioFixo(AGORA),
        abrir=sem_rede,
    )

    assert enviador.enviar(APARELHO, Aviso("a", "b")) is ResultadoDoEnvio.FALHOU
    assert "um-aparelho" not in caplog.text


def test_chave_errada_e_recusada_sem_repetir_o_valor() -> None:
    with pytest.raises(ChaveDoLembreteInvalida) as erro:
        ler_chave_privada("valor-que-nao-e-chave")

    assert "valor-que-nao-e-chave" not in str(erro.value)


def test_o_envio_confia_nas_autoridades_do_sistema_operacional() -> None:
    # Sem isso, no Windows o certificado da Apple era recusado ("unable to get local issuer
    # certificate") e nenhum aviso saía.
    https = [
        gerenciador
        for gerenciador in getattr(_abridor(), "handlers", [])
        if isinstance(gerenciador, urllib.request.HTTPSHandler)
    ]

    assert len(https) == 1
    assert isinstance(getattr(https[0], "_context", None), truststore.SSLContext)
