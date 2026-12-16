"""O modelo de leitura do caderno de erros. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from estudos.avaliacao.adaptadores.saida.modelos import ResultadoRegistro
from estudos.avaliacao.dominio.padroes import Resultado
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro


class RepositorioDeResultadosPostgres:
    """Cumpre a porta `RepositorioDeResultados`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def ultima_posicao(self) -> int:
        return self._sessao.scalar(select(func.max(ResultadoRegistro.posicao))) or 0

    def registrar(self, resultados: Sequence[Resultado]) -> None:
        if not resultados:
            return
        linhas = [
            {
                "posicao": r.posicao,
                "tentativa_id": r.tentativa_id,
                "conceito_id": r.conceito_id,
                "fonte": r.fonte.value,
                "acertou": r.acertou,
                "tipo_de_erro": None if r.tipo_de_erro is None else r.tipo_de_erro.value,
                "confianca": None if r.confianca is None else r.confianca.value,
                "feita_em": r.feita_em,
            }
            for r in resultados
        ]
        # Duas telas abrindo juntas tentam guardar a mesma: a segunda não muda nada.
        self._sessao.execute(insert(ResultadoRegistro).values(linhas).on_conflict_do_nothing())

    def anular(self, tentativa_id: TentativaId, *, antes_de: int, em: datetime) -> None:
        self._sessao.execute(
            update(ResultadoRegistro)
            .where(
                ResultadoRegistro.tentativa_id == tentativa_id,
                ResultadoRegistro.posicao < antes_de,
                ResultadoRegistro.anulada_em.is_(None),
            )
            .values(anulada_em=em)
        )

    def listar(self) -> Sequence[Resultado]:
        consulta = (
            select(ResultadoRegistro)
            .where(ResultadoRegistro.anulada_em.is_(None))
            .order_by(ResultadoRegistro.feita_em, ResultadoRegistro.posicao)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]


def _para_dominio(registro: ResultadoRegistro) -> Resultado:
    return Resultado(
        posicao=registro.posicao,
        tentativa_id=TentativaId(registro.tentativa_id),
        conceito_id=ConceitoId(registro.conceito_id),
        fonte=Fonte(registro.fonte),
        acertou=registro.acertou,
        tipo_de_erro=None if registro.tipo_de_erro is None else TipoDeErro(registro.tipo_de_erro),
        confianca=None if registro.confianca is None else Confianca(registro.confianca),
        feita_em=registro.feita_em,
    )
