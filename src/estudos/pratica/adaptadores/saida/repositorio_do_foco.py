"""O foco no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.modelos import AreaEmFocoRegistro
from estudos.pratica.dominio.foco import Foco


class RepositorioDoFocoPostgres:
    """Cumpre a porta `RepositorioDoFoco`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self) -> Foco:
        return Foco(areas=frozenset(self._sessao.scalars(select(AreaEmFocoRegistro.area))))

    def incluir(self, area: str) -> None:
        self._sessao.execute(insert(AreaEmFocoRegistro).values(area=area).on_conflict_do_nothing())

    def retirar(self, area: str) -> None:
        self._sessao.execute(delete(AreaEmFocoRegistro).where(AreaEmFocoRegistro.area == area))
