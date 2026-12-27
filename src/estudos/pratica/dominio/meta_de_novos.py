"""A meta de cards novos por dia, que é de cada espaço (ADR 0048 e ADR 0064)."""

from __future__ import annotations

from estudos.pratica.dominio.erros import MetaDeNovosInvalida

META_INICIAL = 5
"""De um espaço que o Rafael acabou de criar."""

META_MAXIMA = 100


def validar_meta(meta: int) -> int:
    """Zero pausa os cards novos do espaço; os vencidos continuam."""
    if not 0 <= meta <= META_MAXIMA:
        raise MetaDeNovosInvalida(f"A meta de cards novos vai de 0 a {META_MAXIMA}.")
    return meta


def quantos_novos(*, meta: int, iniciados_hoje: int, continuar: bool = False) -> int:
    """Quantos cards novos a sessão traz (ADR 0048).

    Até a meta, os que faltam. Cumprida a meta, um por vez se o Rafael quiser continuar.
    """
    faltam = max(0, meta - iniciados_hoje)
    if faltam == 0 and continuar:
        return 1
    return faltam
