"""O modelo de leitura de Avaliação no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from estudos.avaliacao.adaptadores.saida.modelos import RespostaRegistro
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota


class RepositorioDeRespostasPostgres:
    """Cumpre a porta `RepositorioDeRespostas`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def ultima_posicao(self) -> int:
        return self._sessao.scalar(select(func.max(RespostaRegistro.posicao))) or 0

    def registrar(self, respostas: Sequence[Resposta]) -> None:
        if not respostas:
            return
        linhas = [
            {
                "posicao": r.posicao,
                "card_id": r.card_id,
                "conceito_id": r.conceito_id,
                "nota": r.nota.value,
                "confianca": None if r.confianca is None else r.confianca.value,
                "dia_de_estudo": r.dia_de_estudo,
                "era_nova": r.era_nova,
                "respondida_em": r.respondida_em,
                "revisao_id": r.revisao_id,
            }
            for r in respostas
        ]
        # Duas telas abrindo juntas tentam guardar a mesma: a segunda não muda nada.
        self._sessao.execute(insert(RespostaRegistro).values(linhas).on_conflict_do_nothing())

    def anular(self, revisao_ids: Sequence[RevisaoId], *, em: datetime) -> None:
        if not revisao_ids:
            return
        # Repetir é inofensivo: quem já está anulada guarda o primeiro instante.
        self._sessao.execute(
            update(RespostaRegistro)
            .where(
                RespostaRegistro.revisao_id.in_(list(revisao_ids)),
                RespostaRegistro.anulada_em.is_(None),
            )
            .values(anulada_em=em)
        )

    def listar(self) -> Sequence[Resposta]:
        consulta = (
            select(RespostaRegistro)
            .where(RespostaRegistro.anulada_em.is_(None))
            .order_by(RespostaRegistro.respondida_em, RespostaRegistro.posicao)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]


def _para_dominio(registro: RespostaRegistro) -> Resposta:
    return Resposta(
        posicao=registro.posicao,
        card_id=CardId(registro.card_id),
        conceito_id=ConceitoId(registro.conceito_id),
        nota=Nota(registro.nota),
        confianca=None if registro.confianca is None else Confianca(registro.confianca),
        dia_de_estudo=registro.dia_de_estudo,
        era_nova=registro.era_nova,
        respondida_em=registro.respondida_em,
        revisao_id=None if registro.revisao_id is None else RevisaoId(registro.revisao_id),
    )
