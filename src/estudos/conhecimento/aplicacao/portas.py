"""Portas de saída de Conhecimento."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import Protocol

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.conceito import Conceito


class RepositorioDeConceitos(Protocol):
    def obter(self, conceito_id: ConceitoId) -> Conceito | None: ...

    def obter_varios(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Conceito]:
        """Os conceitos pedidos que existem, em qualquer ordem."""
        ...

    def salvar(self, conceito: Conceito) -> None: ...

    def travar_propostas(self) -> None:
        """Até o fim da transação, ninguém mais procura repetido e cria ao mesmo tempo."""
        ...

    def listar(self, *, situacao: SituacaoDeAprovacao) -> Sequence[Conceito]:
        """Os conceitos naquela situação, por nome (sem diferenciar maiúsculas) e depois por id."""
        ...
