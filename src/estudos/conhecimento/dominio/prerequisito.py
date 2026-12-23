"""Pré-requisito entre conceitos: "A precisa de B" (ADR 0062).

As ligações formam um grafo sem ciclo: um conceito não precisa de si mesmo, nem direta nem
indiretamente. A ligação tirada fica guardada, para voltar e para o assistente não recriar.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from estudos.conhecimento.contratos.conceito import ConceitoId


@dataclass(frozen=True)
class Prerequisito:
    conceito_id: ConceitoId
    """O conceito que precisa do outro."""
    prerequisito_id: ConceitoId
    """O que é preciso saber antes."""
    removido: bool = False


def fecharia_ciclo(
    ligacoes: Iterable[Prerequisito], *, conceito_id: ConceitoId, prerequisito_id: ConceitoId
) -> bool:
    """Se ligar os dois faria um conceito precisar dele mesmo. As removidas não contam."""
    precisa_de: dict[ConceitoId, list[ConceitoId]] = {}
    for ligacao in ligacoes:
        if not ligacao.removido:
            precisa_de.setdefault(ligacao.conceito_id, []).append(ligacao.prerequisito_id)

    # Há ciclo quando o pré-requisito já precisa, por algum caminho, do próprio conceito.
    a_visitar, vistos = [prerequisito_id], {prerequisito_id}
    while a_visitar:
        atual = a_visitar.pop()
        if atual == conceito_id:
            return True
        for seguinte in precisa_de.get(atual, []):
            if seguinte not in vistos:
                vistos.add(seguinte)
                a_visitar.append(seguinte)
    return False
