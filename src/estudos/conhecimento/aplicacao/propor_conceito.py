"""Caso de uso: propor um conceito novo (ele só vale depois de aprovado)."""

from __future__ import annotations

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.conhecimento.dominio.conceito import Conceito


class ProporConceito:
    def __init__(self, *, conceitos: RepositorioDeConceitos, ids: GeradorDeIds) -> None:
        self._conceitos = conceitos
        self._ids = ids

    def executar(
        self, *, nome: str, area: str | None = None, nivel: NivelDoConceito | None = None
    ) -> ConceitoId:
        conceito = Conceito.propor(
            id=ConceitoId(self._ids.novo()), nome=nome, area=area, nivel=nivel
        )
        self._conceitos.salvar(conceito)
        return conceito.id
