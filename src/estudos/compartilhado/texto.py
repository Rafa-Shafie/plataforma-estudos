"""Comparação de textos curtos, sem LLM: para reconhecer a mesma frente ou o mesmo assunto."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

# Não distinguem uma pergunta de outra. "Como", "quando", "não" e "sem" distinguem e ficam.
_ARTIGOS = {"a", "o", "as", "os", "um", "uma", "uns", "umas"}
_PREPOSICOES = {"de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "ao", "aos"}
_ENCHIMENTO = {"que", "e", "ser", "se", "qual", "quais", "para", "por", "com"}
_PALAVRAS_SEM_PESO = frozenset(_ARTIGOS | _PREPOSICOES | _ENCHIMENTO)
# Uma palavra (com o + ou # de "B+" e "C#") ou um operador, como "==" e "&&".
_PALAVRA = re.compile(
    r"""[^\W_]+[+#]*|[^\w\s.,;:?!"'\u201c\u201d\u2018\u2019\u2026\u2013\u2014()\[\]{}\-/`]+"""
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NUMERO_LONGO = re.compile(r"\d(?:[ .\-/()]?\d){8,}")
# Só o acento de letra: o risco do "≠" também é um combinante e precisa ficar.
_ACENTO_DE_LETRA = re.compile(r"(?<=[a-z])[\u0300-\u036f]+")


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
        return 1.0 if chave(um) == chave(outro) else 0.0
    return len(de_um & do_outro) / len(de_um | do_outro)


def mais_parecido(texto: str, outros: Iterable[str], *, a_partir_de: float) -> str | None:
    """O mais parecido dos `outros`, se algum chegar ao limite."""
    achado, maior = None, 0.0
    for outro in outros:
        quanto = semelhanca(texto, outro)
        if quanto >= a_partir_de and quanto > maior:
            achado, maior = outro, quanto
    return achado


def chave(texto: str) -> str:
    """O texto sem diferença de maiúscula nem de espaço sobrando."""
    return " ".join(texto.split()).casefold()


def _singular(palavra: str) -> str:
    return palavra[:-1] if len(palavra) > 3 and palavra.endswith("s") else palavra


def tem_email(texto: str) -> bool:
    return bool(_EMAIL.search(texto))


def tem_dado_pessoal(texto: str) -> bool:
    """Só o óbvio: um e-mail, ou nove dígitos ou mais (CPF, CNPJ, telefone, cartão)."""
    return bool(_EMAIL.search(texto) or _NUMERO_LONGO.search(texto))
