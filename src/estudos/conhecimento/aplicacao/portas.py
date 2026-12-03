"""Portas de saída de Conhecimento."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.conceito import Conceito


class RepositorioDeConceitos(Protocol):
    def obter(self, conceito_id: ConceitoId) -> Conceito | None: ...

    def salvar(self, conceito: Conceito) -> None: ...

    def listar(self, *, situacao: SituacaoDeAprovacao) -> Sequence[Conceito]:
        """Os conceitos naquela situação, por nome (sem diferenciar maiúsculas) e depois por id."""
        ...
