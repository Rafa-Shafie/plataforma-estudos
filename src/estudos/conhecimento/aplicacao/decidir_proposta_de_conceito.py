"""Casos de uso: o Rafael aprova ou descarta um conceito proposto."""

from __future__ import annotations

from estudos.conhecimento.aplicacao.erros import ConceitoNaoEncontrado
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.conceito import Conceito


class AprovarConceito:
    def __init__(self, *, conceitos: RepositorioDeConceitos) -> None:
        self._conceitos = conceitos

    def executar(self, *, conceito_id: ConceitoId) -> None:
        conceito = _obter(self._conceitos, conceito_id)
        conceito.aprovar()
        self._conceitos.salvar(conceito)


class DescartarConceito:
    def __init__(self, *, conceitos: RepositorioDeConceitos) -> None:
        self._conceitos = conceitos

    def executar(self, *, conceito_id: ConceitoId) -> None:
        conceito = _obter(self._conceitos, conceito_id)
        conceito.descartar()
        self._conceitos.salvar(conceito)


def _obter(conceitos: RepositorioDeConceitos, conceito_id: ConceitoId) -> Conceito:
    conceito = conceitos.obter(conceito_id)
    if conceito is None:
        raise ConceitoNaoEncontrado(conceito_id)
    return conceito
