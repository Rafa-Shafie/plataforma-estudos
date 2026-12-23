"""O foco no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from estudos.curriculo.contratos.curso import CursoId
from estudos.pratica.adaptadores.saida.modelos import AreaEmFocoRegistro, CursoEmFocoRegistro
from estudos.pratica.dominio.foco import Foco


class RepositorioDoFocoPostgres:
    """Cumpre a porta `RepositorioDoFoco`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self) -> Foco:
        cursos = self._sessao.scalars(select(CursoEmFocoRegistro.curso_id))
        return Foco(
            areas=frozenset(self._sessao.scalars(select(AreaEmFocoRegistro.area))),
            cursos=frozenset(CursoId(c) for c in cursos),
        )

    def incluir(self, area: str) -> None:
        self._sessao.execute(insert(AreaEmFocoRegistro).values(area=area).on_conflict_do_nothing())

    def retirar(self, area: str) -> None:
        self._sessao.execute(delete(AreaEmFocoRegistro).where(AreaEmFocoRegistro.area == area))

    def incluir_curso(self, curso_id: CursoId) -> None:
        self._sessao.execute(
            insert(CursoEmFocoRegistro).values(curso_id=curso_id).on_conflict_do_nothing()
        )

    def retirar_curso(self, curso_id: CursoId) -> None:
        self._sessao.execute(
            delete(CursoEmFocoRegistro).where(CursoEmFocoRegistro.curso_id == curso_id)
        )
