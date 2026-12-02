"""Erros dos casos de uso de Conhecimento."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.conhecimento.contratos.conceito import ConceitoId


class ConceitoNaoEncontrado(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(f"Conceito {conceito_id} não encontrado.")
        self.conceito_id = conceito_id
