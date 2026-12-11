"""Listas longas saem em páginas (ADR 0043)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from estudos.compartilhado.erros import ErroDeDominio

ITENS_POR_PAGINA = 100
MAXIMO_POR_PAGINA = 200


class PaginaInvalida(ErroDeDominio):
    """A página pedida não existe ou o tamanho passa do limite."""


@dataclass(frozen=True)
class Pagina[T]:
    itens: tuple[T, ...]
    total: int
    numero: int
    paginas: int


def paginar[T](itens: Sequence[T], *, numero: int, por_pagina: int) -> Pagina[T]:
    """A página `numero` (a primeira é 1). Depois da última, vem vazia."""
    if numero < 1:
        raise PaginaInvalida("A primeira página é a 1.")
    if not 1 <= por_pagina <= MAXIMO_POR_PAGINA:
        raise PaginaInvalida(f"São de 1 a {MAXIMO_POR_PAGINA} itens por página.")
    inicio = (numero - 1) * por_pagina
    return Pagina(
        itens=tuple(itens[inicio : inicio + por_pagina]),
        total=len(itens),
        numero=numero,
        paginas=-(-len(itens) // por_pagina),
    )
