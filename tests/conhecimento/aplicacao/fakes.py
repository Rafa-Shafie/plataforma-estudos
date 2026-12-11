"""Fake do repositório de conceitos."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.conceito import Conceito


class RepositorioDeConceitosEmMemoria:
    def __init__(self) -> None:
        self._conceitos: dict[ConceitoId, Conceito] = {}

    def travar_propostas(self) -> None:
        pass  # não há concorrência em memória

    def obter(self, conceito_id: ConceitoId) -> Conceito | None:
        return self._conceitos.get(conceito_id)

    def obter_varios(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Conceito]:
        return [self._conceitos[i] for i in set(conceito_ids) if i in self._conceitos]

    def salvar(self, conceito: Conceito) -> None:
        self._conceitos[conceito.id] = conceito

    def listar(self, *, situacao: SituacaoDeAprovacao) -> Sequence[Conceito]:
        na_situacao = [c for c in self._conceitos.values() if c.situacao is situacao]
        return sorted(na_situacao, key=lambda conceito: (conceito.nome.casefold(), conceito.id))
