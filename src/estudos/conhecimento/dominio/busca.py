"""Como um conceito é encontrado por nome e área (ADR 0027 e ADR 0040)."""

from __future__ import annotations

import unicodedata

from estudos.conhecimento.dominio.conceito import Conceito


def combina(conceito: Conceito, termo: str) -> bool:
    """Todas as palavras do termo aparecem no nome ou na área; acento e maiúscula não contam."""
    return tem_as_palavras(f"{conceito.nome} {conceito.area or ''}", termo)


def tem_as_palavras(texto: str, termo: str) -> bool:
    """Todas as palavras do termo aparecem no texto; acento e maiúscula não contam."""
    onde = _sem_acento_nem_maiuscula(texto)
    return all(palavra in onde for palavra in _sem_acento_nem_maiuscula(termo).split())


def e_o_mesmo(conceito: Conceito, outro: Conceito) -> bool:
    """Mesmo nome e mesma área; acento, maiúscula e espaço sobrando não contam (ADR 0040)."""
    return chave(conceito.nome) == chave(outro.nome) and chave(conceito.area) == chave(outro.area)


def chave(texto: str | None) -> str:
    """O texto para comparar: sem acento, maiúscula nem espaço sobrando."""
    return " ".join(_sem_acento_nem_maiuscula(texto or "").split())


def _sem_acento_nem_maiuscula(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(letra for letra in decomposto if not unicodedata.combining(letra))
