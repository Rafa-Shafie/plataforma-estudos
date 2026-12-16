"""O caderno de erros no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.saida.modelos import TentativaRegistro
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro
from estudos.pratica.dominio.tentativa import Questao, Tentativa

# Número do cadeado do Postgres que protege o registro no caderno (os outros são 001 a 004).
_CADEADO_DO_CADERNO = 7_242_005


class RepositorioDeTentativasPostgres:
    """Cumpre a porta `RepositorioDeTentativas`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def travar(self) -> None:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DO_CADERNO)))

    def obter(self, tentativa_id: TentativaId) -> Tentativa | None:
        registro = self._sessao.get(TentativaRegistro, tentativa_id)
        return None if registro is None else _para_dominio(registro)

    def salvar(self, tentativa: Tentativa) -> None:
        questao = tentativa.questao
        confianca = tentativa.confianca
        tipo = tentativa.tipo_de_erro
        self._sessao.merge(
            TentativaRegistro(
                id=tentativa.id,
                fonte=questao.fonte.value,
                atividade=questao.atividade,
                questao=questao.numero,
                feita_em=questao.feita_em,
                conceito_id=tentativa.conceito_id,
                acertou=tentativa.acertou,
                tipo_de_erro=None if tipo is None else tipo.value,
                confianca=None if confianca is None else confianca.value,
                registrada_em=tentativa.registrada_em,
                confirmada_em=tentativa.confirmada_em,
                descartada_em=tentativa.descartada_em,
            )
        )
        self._sessao.flush()

    def listar(self) -> Sequence[Tentativa]:
        consulta = select(TentativaRegistro).order_by(
            TentativaRegistro.feita_em,
            TentativaRegistro.atividade,
            TentativaRegistro.questao,
            TentativaRegistro.id,
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]


def _para_dominio(registro: TentativaRegistro) -> Tentativa:
    return Tentativa(
        id=TentativaId(registro.id),
        questao=Questao(
            Fonte(registro.fonte), registro.atividade, registro.questao, registro.feita_em
        ),
        conceito_id=ConceitoId(registro.conceito_id),
        acertou=registro.acertou,
        tipo_de_erro=None if registro.tipo_de_erro is None else TipoDeErro(registro.tipo_de_erro),
        confianca=None if registro.confianca is None else Confianca(registro.confianca),
        registrada_em=registro.registrada_em,
        confirmada_em=registro.confirmada_em,
        descartada_em=registro.descartada_em,
    )
