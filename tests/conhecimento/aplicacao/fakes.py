"""Fake do repositório de conceitos."""

from __future__ import annotations

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.conceito import Conceito


class RepositorioDeConceitosEmMemoria:
    def __init__(self) -> None:
        self._conceitos: dict[ConceitoId, Conceito] = {}

    def obter(self, conceito_id: ConceitoId) -> Conceito | None:
        return self._conceitos.get(conceito_id)

    def salvar(self, conceito: Conceito) -> None:
        self._conceitos[conceito.id] = conceito
