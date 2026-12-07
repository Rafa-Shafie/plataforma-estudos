"""Como um conceito é encontrado por nome e área (ADR 0027)."""

from __future__ import annotations

import unicodedata

from estudos.conhecimento.dominio.conceito import Conceito


def combina(conceito: Conceito, termo: str) -> bool:
    """Todas as palavras do termo aparecem no nome ou na área; acento e maiúscula não contam."""
    texto = _sem_acento_nem_maiuscula(f"{conceito.nome} {conceito.area or ''}")
    return all(palavra in texto for palavra in _sem_acento_nem_maiuscula(termo).split())


def _sem_acento_nem_maiuscula(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(letra for letra in decomposto if not unicodedata.combining(letra))
