"""Caso de uso: o Rafael corrige nome, área ou nível de um conceito proposto (ADR 0024)."""

from __future__ import annotations

from estudos.conhecimento.aplicacao.erros import ConceitoNaoEncontrado
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito


class EditarConceito:
    def __init__(self, *, conceitos: RepositorioDeConceitos) -> None:
        self._conceitos = conceitos

    def executar(
        self,
        *,
        conceito_id: ConceitoId,
        nome: str,
        area: str | None,
        nivel: NivelDoConceito | None = None,
    ) -> None:
        conceito = self._conceitos.obter(conceito_id)
        if conceito is None:
            raise ConceitoNaoEncontrado(conceito_id)
        conceito.editar(nome=nome, area=area, nivel=nivel)
        self._conceitos.salvar(conceito)
