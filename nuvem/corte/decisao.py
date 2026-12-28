"""Quando cortar o faturamento (ADR 0065, item 16). Sem nada do Google, para poder testar."""

from __future__ import annotations

from collections.abc import Callable, Mapping


def tratar(aviso: Mapping[str, object], *, desligar: Callable[[], None], simulado: bool) -> str:
    """Recebe o aviso do orçamento e desliga quando o gasto chega a ele.

    No ensaio (`simulado`) só diz o que faria. Um aviso sem os valores é erro, e não corta.
    """
    gasto, orcamento = aviso.get("costAmount"), aviso.get("budgetAmount")
    if not isinstance(gasto, int | float) or not isinstance(orcamento, int | float):
        raise ValueError("aviso de orçamento sem os valores")
    if orcamento <= 0:
        raise ValueError("aviso de orçamento sem um valor acima de zero")
    if gasto < orcamento:
        return "abaixo"
    if simulado:
        return "cortaria"
    desligar()
    return "cortou"
