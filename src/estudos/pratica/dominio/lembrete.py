"""O lembrete de revisão (ADR 0055): um aviso por dia, só se houver card para revisar."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, replace
from datetime import date, datetime
from urllib.parse import urlsplit

from estudos.pratica.dominio.erros import HoraDoLembreteInvalida, InscricaoInvalida

HORA_PADRAO = 20
APARELHOS_NO_MAXIMO = 5
TITULO = "Sabiá"

# O servidor manda o aviso para o endereço que o aparelho informa. Só valem os serviços de
# aviso dos navegadores: assim o servidor não chama um endereço qualquer.
_SERVICOS_DE_AVISO = frozenset(
    {"web.push.apple.com", "fcm.googleapis.com", "updates.push.services.mozilla.com"}
)
_SUFIXO_DOS_SERVICOS_DA_MICROSOFT = ".notify.windows.com"
_TAMANHO_DO_ENDERECO = 1000


@dataclass(frozen=True)
class InscricaoDeAviso:
    """O que um aparelho entrega para receber avisos: o endereço dele e as duas chaves."""

    endereco: str
    chave_publica: str
    segredo: str

    def __post_init__(self) -> None:
        if not _endereco_de_aviso(self.endereco):
            raise InscricaoInvalida("O endereço não é de um serviço de avisos conhecido.")
        chave = _decodificar(self.chave_publica)
        if len(chave) != 65 or chave[0] != 4 or len(_decodificar(self.segredo)) != 16:
            raise InscricaoInvalida("As chaves do aparelho não têm o formato esperado.")


@dataclass(frozen=True)
class Lembrete:
    """A hora escolhida (cheia, no fuso do Rafael) e o último dia em que o Sabiá já olhou."""

    hora: int = HORA_PADRAO
    ultimo_dia: date | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.hora <= 23:
            raise HoraDoLembreteInvalida("A hora do lembrete vai de 0 a 23.")

    def esta_na_hora(self, agora_local: datetime) -> bool:
        """Da hora escolhida até o fim do dia, uma vez: o notebook pode ligar atrasado."""
        return agora_local.hour >= self.hora and self.ultimo_dia != agora_local.date()

    def com_hora(self, hora: int) -> Lembrete:
        return replace(self, hora=hora)

    def olhado_em(self, dia: date) -> Lembrete:
        return replace(self, ultimo_dia=dia)


@dataclass(frozen=True)
class Aviso:
    """O que aparece na tela do aparelho. Nunca leva o conteúdo de um card."""

    titulo: str
    corpo: str


AVISO_DE_TESTE = Aviso(TITULO, "Aviso de teste: o lembrete está funcionando.")


def aviso_de_revisao(quantos: int) -> Aviso:
    cards = "card" if quantos == 1 else "cards"
    return Aviso(TITULO, f"{quantos} {cards} para revisar")


def _endereco_de_aviso(endereco: str) -> bool:
    if len(endereco) > _TAMANHO_DO_ENDERECO or any(c.isspace() for c in endereco):
        return False
    try:
        partes = urlsplit(endereco)
        maquina = partes.hostname or ""
    except ValueError:
        return False
    # `netloc` igual à máquina: sem usuário, senha ou porta no endereço.
    if partes.scheme != "https" or partes.netloc.lower() != maquina:
        return False
    return maquina in _SERVICOS_DE_AVISO or maquina.endswith(_SUFIXO_DOS_SERVICOS_DA_MICROSOFT)


def _decodificar(texto: str) -> bytes:
    """Base64 de endereço, com ou sem o `=` do fim. Inválido vira vazio."""
    try:
        return base64.b64decode(texto + "=" * (-len(texto) % 4), altchars=b"-_", validate=True)
    except (binascii.Error, ValueError):
        return b""
