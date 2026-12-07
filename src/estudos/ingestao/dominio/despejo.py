"""O despejo: o que o Rafael lembra de uma aula ou prova, escrito de memória (ADR 0029).

Depois de uma prova ele guarda o assunto e a dúvida, nunca o enunciado.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, datetime

from estudos.compartilhado.instante import exigir_fuso
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.ingestao.contratos.despejo import DespejoId
from estudos.ingestao.dominio.erros import DespejoInvalido
from estudos.pratica.contratos.card import CardId

TAMANHO_MAXIMO_DO_TEXTO = 20_000


def validar_texto(texto: str) -> str:
    """O texto sem as bordas em branco, se couber num despejo."""
    limpo = texto.strip()
    if not limpo:
        raise DespejoInvalido("O despejo não pode ser vazio.")
    if len(limpo) > TAMANHO_MAXIMO_DO_TEXTO:
        raise DespejoInvalido(f"O despejo passa de {TAMANHO_MAXIMO_DO_TEXTO} caracteres.")
    return limpo


def impressao_do_texto(texto: str) -> str:
    """Resumo que reconhece o mesmo texto, mesmo com espaços e quebras de linha diferentes."""
    return hashlib.sha256(" ".join(texto.split()).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Despejo:
    """O texto e a ligação com as propostas que saíram dele."""

    id: DespejoId
    texto: str
    dia_de_estudo: date
    registrado_em: datetime
    conceito_ids: tuple[ConceitoId, ...] = ()
    card_ids: tuple[CardId, ...] = ()

    def __post_init__(self) -> None:
        validar_texto(self.texto)
        exigir_fuso(self.registrado_em)

    @property
    def impressao(self) -> str:
        return impressao_do_texto(self.texto)
