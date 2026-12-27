"""As metas dos espaços no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.pratica.adaptadores.saida.modelos import MetaDoEspacoRegistro


class RepositorioDeMetasPostgres:
    """Cumpre a porta `RepositorioDeMetas`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self) -> Mapping[EspacoId, int]:
        registros = self._sessao.scalars(select(MetaDoEspacoRegistro))
        return {EspacoId(registro.espaco_id): registro.meta for registro in registros}

    def salvar(self, espaco_id: EspacoId, meta: int) -> None:
        self._sessao.merge(MetaDoEspacoRegistro(espaco_id=espaco_id, meta=meta))
        self._sessao.flush()
