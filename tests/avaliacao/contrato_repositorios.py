"""Contrato do repositório de respostas de Avaliação: o fake e o Postgres se comportam igual."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from estudos.avaliacao.aplicacao.portas import RepositorioDeRespostas
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota

AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=UTC)


def uma_resposta(
    posicao: int,
    *,
    nota: Nota = Nota.BOM,
    confianca: Confianca | None = None,
    respondida_em: datetime | None = None,
) -> Resposta:
    return Resposta(
        posicao=posicao,
        card_id=CardId(UUID(int=1)),
        conceito_id=ConceitoId(UUID(int=100)),
        nota=nota,
        confianca=confianca,
        dia_de_estudo=date(2026, 12, 2),
        era_nova=True,
        respondida_em=respondida_em or AGORA + timedelta(minutes=posicao),
    )


class ContratoDoRepositorioDeRespostas:
    def test_vazio_comeca_da_posicao_zero(self, respostas: RepositorioDeRespostas) -> None:
        assert respostas.ultima_posicao() == 0
        assert list(respostas.listar()) == []

    def test_guarda_e_devolve_a_resposta_inteira(self, respostas: RepositorioDeRespostas) -> None:
        marcada = uma_resposta(7, nota=Nota.ERREI, confianca=Confianca.CERTEZA)
        sem_marca = uma_resposta(8)

        respostas.registrar([marcada, sem_marca])

        assert list(respostas.listar()) == [marcada, sem_marca]
        assert respostas.ultima_posicao() == 8

    def test_registrar_de_novo_a_mesma_posicao_nao_duplica_nem_muda(
        self, respostas: RepositorioDeRespostas
    ) -> None:
        respostas.registrar([uma_resposta(1)])

        respostas.registrar([uma_resposta(1, nota=Nota.ERREI), uma_resposta(2)])

        assert [(r.posicao, r.nota) for r in respostas.listar()] == [(1, Nota.BOM), (2, Nota.BOM)]

    def test_lista_na_ordem_em_que_foram_respondidas(
        self, respostas: RepositorioDeRespostas
    ) -> None:
        respostas.registrar(
            [
                uma_resposta(1, respondida_em=AGORA + timedelta(minutes=1)),
                uma_resposta(3, respondida_em=AGORA),
                uma_resposta(2, respondida_em=AGORA),
            ]
        )

        assert [r.posicao for r in respostas.listar()] == [2, 3, 1]
