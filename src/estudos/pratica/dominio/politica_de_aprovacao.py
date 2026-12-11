"""A política de aprovação automática (ADR 0042): o que segura um card na fila.

Determinística e sem LLM. Ela confere forma, repetição e procedência; se o verso está certo,
ela não sabe. A marca de dúvida do assistente só serve para segurar, nunca para liberar.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

VERSAO_DA_POLITICA = 1
"""Sobe quando uma conferência muda: fica gravada em cada card que entrou sozinho."""

SEMELHANCA_QUE_SEGURA_A_FRENTE = 0.8
SEMELHANCA_QUE_SEGURA_O_NOME = 0.75

# Não distinguem uma pergunta de outra. "Como", "quando", "não" e "sem" distinguem e ficam.
_ARTIGOS = {"a", "o", "as", "os", "um", "uma", "uns", "umas"}
_PREPOSICOES = {"de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "ao", "aos"}
_ENCHIMENTO = {"que", "e", "ser", "se", "qual", "quais", "para", "por", "com"}
_PALAVRAS_SEM_PESO = frozenset(_ARTIGOS | _PREPOSICOES | _ENCHIMENTO)
# Uma palavra (com o + ou # de "B+" e "C#") ou um operador, como "==" e "&&".
_PALAVRA = re.compile(
    r"""[^\W_]+[+#]*|[^\w\s.,;:?!"'\u201c\u201d\u2018\u2019\u2026\u2013\u2014()\[\]{}\-/`]+"""
)
# Só o acento de letra: o risco do "≠" também é um combinante e precisa ficar.
_ACENTO_DE_LETRA = re.compile(r"(?<=[a-z])[\u0300-\u036f]+")


@dataclass(frozen=True)
class PoliticaDeAprovacao:
    """Os interruptores do Rafael. De fábrica, desligados."""

    ligada: bool = False
    mudada_em: datetime | None = None
    conferencia: bool = False
    """O que entraria sozinho espera antes o parecer de um segundo modelo (ADR 0046)."""


def palavras(texto: str) -> frozenset[str]:
    """As palavras que pesam numa comparação: sem acento, sem maiúscula, sem plural em "s"."""
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    sem_acento = unicodedata.normalize("NFC", _ACENTO_DE_LETRA.sub("", decomposto))
    achadas = (_singular(palavra) for palavra in _PALAVRA.findall(sem_acento))
    return frozenset(palavra for palavra in achadas if palavra not in _PALAVRAS_SEM_PESO)


def semelhanca(um: str, outro: str) -> float:
    """Palavras em comum sobre o total de palavras, de 0 a 1."""
    de_um, do_outro = palavras(um), palavras(outro)
    if not de_um or not do_outro:
        return 1.0 if _chave(um) == _chave(outro) else 0.0
    return len(de_um & do_outro) / len(de_um | do_outro)


def mais_parecido(texto: str, outros: Iterable[str], *, a_partir_de: float) -> str | None:
    """O mais parecido dos `outros`, se algum chegar ao limite."""
    achado, maior = None, 0.0
    for outro in outros:
        quanto = semelhanca(texto, outro)
        if quanto >= a_partir_de and quanto > maior:
            achado, maior = outro, quanto
    return achado


def motivos_para_segurar(
    *,
    frente: str,
    verso: str,
    outras_frentes: Iterable[str],
    nome_parecido: str | None,
    duvidoso: bool,
) -> tuple[str, ...]:
    """Por que o card espera o Rafael. Vazio quer dizer que ele pode entrar."""
    motivos = []
    if duvidoso:
        motivos.append("O assistente marcou como duvidoso.")
    if _chave(frente) == _chave(verso):
        motivos.append("O verso é igual à frente.")
    parecida = mais_parecido(frente, outras_frentes, a_partir_de=SEMELHANCA_QUE_SEGURA_A_FRENTE)
    if parecida is not None:
        motivos.append(f"Frente muito parecida com outra deste conceito: “{parecida}”.")
    if nome_parecido is not None:
        motivos.append(f"Conceito novo com nome parecido com o de “{nome_parecido}”.")
    return tuple(motivos)


def _chave(texto: str) -> str:
    return " ".join(texto.split()).casefold()


def _singular(palavra: str) -> str:
    return palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra
