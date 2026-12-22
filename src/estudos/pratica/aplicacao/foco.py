"""Casos de uso do foco (ADR 0059). São atos do Rafael, só na PWA."""

from __future__ import annotations

from estudos.conhecimento.contratos.conceito import ConsultaDeConceitos
from estudos.pratica.aplicacao.erros import AreaInexistente
from estudos.pratica.aplicacao.portas import RepositorioDoFoco


class ConsultarFoco:
    def __init__(self, *, foco: RepositorioDoFoco) -> None:
        self._foco = foco

    def executar(self) -> tuple[str, ...]:
        return tuple(sorted(self._foco.obter().areas, key=lambda area: (area.casefold(), area)))


class PorAreaEmFoco:
    def __init__(self, *, foco: RepositorioDoFoco, conceitos: ConsultaDeConceitos) -> None:
        self._foco = foco
        self._conceitos = conceitos

    def executar(self, *, area: str) -> None:
        """Só entra uma área que algum conceito tem. Repetir não muda nada."""
        if all(resumo.area != area for resumo in self._conceitos.buscar("")):
            raise AreaInexistente(area)
        self._foco.incluir(area)


class TirarAreaDoFoco:
    def __init__(self, *, foco: RepositorioDoFoco) -> None:
        self._foco = foco

    def executar(self, *, area: str) -> None:
        """Vale também para uma área que já não existe: ela não pode ficar presa no foco."""
        self._foco.retirar(area)
