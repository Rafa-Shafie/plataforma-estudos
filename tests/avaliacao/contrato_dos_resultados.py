"""Contrato do modelo de leitura do caderno de erros (ADR 0054): o fake e o Postgres iguais."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from estudos.avaliacao.aplicacao.portas import RepositorioDeResultados
from estudos.avaliacao.dominio.padroes import Resultado
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro

AGORA = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
DIA = date(2026, 12, 10)


def resultado(posicao: int, *, tentativa: int = 1, dia: date = DIA) -> Resultado:
    return Resultado(
        posicao=posicao,
        tentativa_id=TentativaId(UUID(int=tentativa)),
        conceito_id=ConceitoId(UUID(int=99)),
        fonte=Fonte.SIMULADO,
        acertou=False,
        tipo_de_erro=TipoDeErro.LACUNA,
        confianca=Confianca.TALVEZ,
        feita_em=dia,
    )


class ContratoDosResultados:
    def test_vazio_comeca_do_zero(self, resultados: RepositorioDeResultados) -> None:
        resultados.registrar([])

        assert resultados.ultima_posicao() == 0
        assert resultados.listar() == []

    def test_guarda_uma_vez_por_posicao_e_devolve_por_dia(
        self, resultados: RepositorioDeResultados
    ) -> None:
        ontem = resultado(7, tentativa=2, dia=DIA - timedelta(days=1))
        resultados.registrar([resultado(3), ontem])
        resultados.registrar([resultado(3)])

        assert resultados.listar() == [ontem, resultado(3)]
        assert resultados.ultima_posicao() == 7

    def test_anular_so_pega_o_que_veio_antes(self, resultados: RepositorioDeResultados) -> None:
        resultados.registrar([resultado(1), resultado(5), resultado(2, tentativa=2)])
        anulada = TentativaId(UUID(int=1))

        resultados.anular(anulada, antes_de=4, em=AGORA)
        resultados.anular(anulada, antes_de=4, em=AGORA)

        assert [r.posicao for r in resultados.listar()] == [2, 5]
        assert resultados.ultima_posicao() == 5
