"""Sinal de vida do notebook para o healthchecks.io (ADR 0041, item 6).

Dois avisos, cada um com o endereço secreto dele no arquivo de configuração:

- `ESTUDOS_AVISO_SERVIDOR_URL`: a cada poucos minutos, depois de conferir o servidor e o túnel;
- `ESTUDOS_AVISO_COPIA_URL`: ao fim de cada cópia diária do banco.

O sinal não consulta o banco (o plano grátis do Neon dorme) e nunca leva dado do Sabiá: é só
uma chamada vazia. Quando o sinal para de chegar, o healthchecks.io manda o e-mail. Os
endereços são tratados como senha: nada aqui os escreve em registro ou em mensagem de erro.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from collections.abc import Callable, Mapping

VARIAVEL_DO_AVISO_DO_SERVIDOR = "ESTUDOS_AVISO_SERVIDOR_URL"
VARIAVEL_DO_AVISO_DA_COPIA = "ESTUDOS_AVISO_COPIA_URL"
PREFIXO_DO_SERVICO = "https://hc-ping.com/"

SAUDE_DA_API = "http://127.0.0.1:8000/api/saude"
PRONTIDAO_DO_TUNEL = "http://127.0.0.1:20241/ready"
"""O cloudflared responde 200 aqui só enquanto tem conexão com a Cloudflare."""

SEGUNDOS_DE_ESPERA = 10.0

Abridor = Callable[[str, float], int]
"""Chama o endereço e devolve o código HTTP. Levanta `OSError` se nem chegou a responder."""


class AvisoInvalido(ValueError):
    """O endereço do aviso não é um endereço do healthchecks.io. Não repete o valor."""


def abrir_endereco(endereco: str, segundos: float) -> int:
    """Chamada de verdade. Só aceita http e https, e devolve o código da resposta."""
    if not endereco.startswith(("http://", "https://")):
        raise AvisoInvalido("O endereço precisa começar com http:// ou https://.")
    pedido = urllib.request.Request(endereco, headers={"User-Agent": "sabia-aviso"})
    try:
        with urllib.request.urlopen(pedido, timeout=segundos) as resposta:
            return int(resposta.status)
    except urllib.error.HTTPError as erro:
        return int(erro.code)


def endereco_do_aviso(configuracao: Mapping[str, str], variavel: str) -> str | None:
    """O endereço configurado, ou nada se a variável não existe. Inválido levanta erro."""
    valor = configuracao.get(variavel, "").strip()
    if not valor:
        return None
    if not valor.startswith(PREFIXO_DO_SERVICO):
        raise AvisoInvalido(f"{variavel} precisa começar com {PREFIXO_DO_SERVICO}")
    return valor.rstrip("/")


def enviar_sinal(endereco: str, *, falhou: bool = False, abrir: Abridor = abrir_endereco) -> bool:
    """Manda o sinal (ou o sinal de falha, que avisa na hora). Nunca levanta: avisar não pode
    derrubar a cópia nem a conferência. Devolve se o healthchecks.io recebeu."""
    alvo = f"{endereco}/fail" if falhou else endereco
    try:
        return abrir(alvo, SEGUNDOS_DE_ESPERA) == 200
    except (OSError, AvisoInvalido):
        return False


def conferir_o_servidor(abrir: Abridor = abrir_endereco) -> list[str]:
    """O que está errado agora no notebook; lista vazia quando está tudo certo."""
    problemas: list[str] = []
    for nome, endereco in (("servidor", SAUDE_DA_API), ("túnel", PRONTIDAO_DO_TUNEL)):
        try:
            codigo = abrir(endereco, SEGUNDOS_DE_ESPERA)
        except OSError:
            problemas.append(f"{nome}: não respondeu")
            continue
        if codigo != 200:
            problemas.append(f"{nome}: respondeu {codigo}")
    return problemas
