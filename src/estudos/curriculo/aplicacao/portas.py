"""Portas de saída do Currículo."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from estudos.curriculo.contratos.curso import CursoId
from estudos.curriculo.dominio.curso import Curso


class RepositorioDeCursos(Protocol):
    def travar(self) -> None:
        """Até o fim da transação, ninguém mais muda os cursos ao mesmo tempo."""
        ...

    def obter(self, curso_id: CursoId) -> Curso | None: ...

    def salvar(self, curso: Curso) -> None:
        """Guarda o curso e os módulos dele."""
        ...

    def listar(self) -> Sequence[Curso]:
        """Todos, inclusive os removidos, do mais antigo ao mais novo; empate pelo id."""
        ...
