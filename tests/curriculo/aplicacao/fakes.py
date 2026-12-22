"""Fakes das portas do Currículo."""

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy

from estudos.curriculo.contratos.curso import CursoId
from estudos.curriculo.dominio.curso import Curso


class RepositorioDeCursosEmMemoria:
    def __init__(self) -> None:
        self._cursos: dict[CursoId, Curso] = {}

    def travar(self) -> None:
        """Um processo só: não há o que travar."""

    def obter(self, curso_id: CursoId) -> Curso | None:
        return deepcopy(self._cursos.get(curso_id))

    def salvar(self, curso: Curso) -> None:
        self._cursos[curso.id] = deepcopy(curso)

    def listar(self) -> Sequence[Curso]:
        return [
            deepcopy(c) for c in sorted(self._cursos.values(), key=lambda c: (c.criado_em, c.id))
        ]
