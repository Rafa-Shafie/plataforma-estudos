"""Repositório de conceitos no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.modelos import ConceitoRegistro
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.conceito import Conceito


class RepositorioDeConceitosPostgres:
    """Cumpre a porta `RepositorioDeConceitos`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self, conceito_id: ConceitoId) -> Conceito | None:
        registro = self._sessao.get(ConceitoRegistro, conceito_id)
        if registro is None:
            return None
        return Conceito(
            id=ConceitoId(registro.id),
            nome=registro.nome,
            area=registro.area,
            situacao=SituacaoDeAprovacao(registro.situacao),
        )

    def salvar(self, conceito: Conceito) -> None:
        self._sessao.merge(
            ConceitoRegistro(
                id=conceito.id,
                nome=conceito.nome,
                area=conceito.area,
                situacao=conceito.situacao.value,
            )
        )
        self._sessao.flush()
