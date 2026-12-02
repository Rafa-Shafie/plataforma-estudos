"""Portas de saída de Conhecimento."""

from __future__ import annotations

from typing import Protocol

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.conceito import Conceito


class RepositorioDeConceitos(Protocol):
    def obter(self, conceito_id: ConceitoId) -> Conceito | None: ...

    def salvar(self, conceito: Conceito) -> None: ...
