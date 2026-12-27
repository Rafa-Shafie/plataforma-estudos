"""Casos de uso do foco (ADR 0059 e ADR 0061). Marcar é ato do Rafael, só na PWA."""

from __future__ import annotations

from dataclasses import dataclass

from estudos.conhecimento.contratos.conceito import ConsultaDeConceitos
from estudos.curriculo.contratos.curso import ConsultaDeCursos, CursoId
from estudos.pratica.aplicacao.erros import AreaInexistente, CursoSemFoco
from estudos.pratica.aplicacao.portas import RepositorioDoFoco
from estudos.pratica.dominio.foco import FocoDoMomento


def foco_do_momento(foco: RepositorioDoFoco, cursos: ConsultaDeCursos) -> FocoDoMomento:
    """Junta o que foi marcado com os conceitos dos cursos.

    Um curso marcado que foi removido, ou virou "só acompanhar", não conta.
    """
    marcado = foco.obter()
    valendo = cursos.para_o_foco(marcado.cursos)
    return FocoDoMomento(
        areas=marcado.areas,
        conceitos=frozenset().union(*(c.conceito_ids for c in valendo.values())),
        ligado=bool(marcado.areas or valendo),
        curso_vazio=any(not curso.conceito_ids for curso in valendo.values()),
    )


@dataclass(frozen=True)
class FocoMarcado:
    areas: tuple[str, ...]
    cursos: tuple[CursoId, ...]


class ConsultarFoco:
    def __init__(self, *, foco: RepositorioDoFoco, cursos: ConsultaDeCursos) -> None:
        self._foco = foco
        self._cursos = cursos

    def executar(self) -> FocoMarcado:
        marcado = self._foco.obter()
        return FocoMarcado(
            areas=tuple(sorted(marcado.areas, key=lambda area: (area.casefold(), area))),
            cursos=tuple(sorted(self._cursos.para_o_foco(marcado.cursos))),
        )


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


class PorCursoEmFoco:
    def __init__(self, *, foco: RepositorioDoFoco, cursos: ConsultaDeCursos) -> None:
        self._foco = foco
        self._cursos = cursos

    def executar(self, *, curso_id: CursoId) -> None:
        """Repetir não muda nada."""
        if curso_id not in self._cursos.para_o_foco([curso_id]):
            raise CursoSemFoco
        self._foco.incluir_curso(curso_id)


class TirarCursoDoFoco:
    def __init__(self, *, foco: RepositorioDoFoco) -> None:
        self._foco = foco

    def executar(self, *, curso_id: CursoId) -> None:
        self._foco.retirar_curso(curso_id)
