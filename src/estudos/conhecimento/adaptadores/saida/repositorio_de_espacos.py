"""Espaços no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.modelos import AreaDoEspacoRegistro, EspacoRegistro
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.espaco import Espaco


class RepositorioDeEspacosPostgres:
    """Cumpre a porta `RepositorioDeEspacos`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def listar(self) -> Sequence[Espaco]:
        consulta = select(EspacoRegistro).order_by(EspacoRegistro.ordem, EspacoRegistro.id)
        return [
            Espaco(id=EspacoId(r.id), nome=r.nome, ordem=r.ordem, padrao=r.padrao)
            for r in self._sessao.scalars(consulta)
        ]

    def salvar(self, espaco: Espaco) -> None:
        self._sessao.merge(
            EspacoRegistro(id=espaco.id, nome=espaco.nome, ordem=espaco.ordem, padrao=espaco.padrao)
        )
        self._sessao.flush()

    def remover(self, espaco_id: EspacoId) -> None:
        self._sessao.execute(
            delete(AreaDoEspacoRegistro).where(AreaDoEspacoRegistro.espaco_id == espaco_id)
        )
        self._sessao.execute(delete(EspacoRegistro).where(EspacoRegistro.id == espaco_id))

    def areas(self) -> Mapping[str, EspacoId]:
        registros = self._sessao.scalars(select(AreaDoEspacoRegistro))
        return {registro.area: EspacoId(registro.espaco_id) for registro in registros}

    def dar_area(self, area: str, espaco_id: EspacoId) -> None:
        self._sessao.merge(AreaDoEspacoRegistro(area=area, espaco_id=espaco_id))
        self._sessao.flush()
