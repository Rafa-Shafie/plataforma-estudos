"""O cenário dos testes de Progresso e de Retrospectiva: respostas publicadas e fakes."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from uuid import UUID

from estudos.avaliacao.aplicacao.consultar_progresso import ConsultarProgresso, Progresso
from estudos.avaliacao.aplicacao.consultar_retrospectiva import (
    ConsultarRetrospectiva,
    Retrospectiva,
)
from estudos.avaliacao.aplicacao.portas import RevisaoPublicada
from estudos.avaliacao.dominio.progresso import Recorte
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoDesfeita, RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.avaliacao.aplicacao.fakes import (
    ConsultaDeCardsFalsa,
    RepositorioDeRespostasEmMemoria,
    RevisoesEmMemoria,
)
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.pratica.aplicacao.cenario import SAO_PAULO
from tests.pratica.aplicacao.fakes import ConsultaDeConceitosFalsa

HOJE = date(2026, 12, 16)  # uma quarta-feira
HEAP, TCP = ConceitoId(UUID(int=100)), ConceitoId(UUID(int=200))


class Cenario:
    def __init__(self) -> None:
        self.revisoes = RevisoesEmMemoria()
        self.respostas = RepositorioDeRespostasEmMemoria()
        self.cards = ConsultaDeCardsFalsa()
        self.conceitos = ConsultaDeConceitosFalsa(GeradorDeIdsSequencial())
        for conceito_id, nome, area in ((HEAP, "Heap", "Árvores"), (TCP, "TCP", "Redes")):
            self.conceitos.definir(conceito_id, SituacaoDeAprovacao.APROVADO, nome=nome, area=area)
        self.relogio = RelogioFixo(datetime.combine(HOJE, time(12), tzinfo=SAO_PAULO))
        self.posicao = 0

    def responder(
        self,
        card: int,
        nota: Nota = Nota.BOM,
        *,
        dia: date = HOJE,
        conceito: ConceitoId = HEAP,
        confianca: Confianca | None = None,
        era_nova: bool = False,
        posicao: int | None = None,
        revisao: int | None = None,
    ) -> None:
        self.posicao = posicao or self.posicao + 1
        card_id = CardId(UUID(int=card))
        self.cards.textos[card_id] = f"Pergunta {card}"
        self.revisoes.publicadas.append(
            RevisaoPublicada(
                posicao=self.posicao,
                evento=RevisaoRegistrada(
                    ocorreu_em=datetime.combine(dia, time(10), tzinfo=SAO_PAULO)
                    + timedelta(seconds=self.posicao),
                    card_id=card_id,
                    conceito_id=conceito,
                    nota=nota,
                    dia_de_estudo=dia,
                    era_nova=era_nova,
                    confianca=confianca,
                    revisao_id=None if revisao is None else RevisaoId(UUID(int=revisao)),
                ),
            )
        )

    def desfazer(self, card: int, revisao: int, *, conceito: ConceitoId = HEAP) -> None:
        """O Rafael desfez a resposta `revisao` do card (ADR 0032)."""
        self.posicao += 1
        self.revisoes.publicadas.append(
            RevisaoPublicada(
                posicao=self.posicao,
                evento=RevisaoDesfeita(
                    ocorreu_em=datetime.combine(HOJE, time(11), tzinfo=SAO_PAULO),
                    revisao_id=RevisaoId(UUID(int=revisao)),
                    card_id=CardId(UUID(int=card)),
                    conceito_id=conceito,
                ),
            )
        )

    def _calendario(self) -> ParametrosDeRevisao:
        return ParametrosDeRevisao(
            meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        )

    def progresso(self, recorte: Recorte = Recorte.MES) -> Progresso:
        consultar = ConsultarProgresso(
            publicadas=self.revisoes,
            respostas=self.respostas,
            conceitos=self.conceitos,
            cards=self.cards,
            relogio=self.relogio,
            calendario=self._calendario(),
            meta_de_novos=10,
        )
        return consultar.executar(recorte=recorte)

    def retrospectiva(self, ano: int | None = None) -> Retrospectiva:
        consultar = ConsultarRetrospectiva(
            publicadas=self.revisoes,
            respostas=self.respostas,
            conceitos=self.conceitos,
            relogio=self.relogio,
            calendario=self._calendario(),
        )
        return consultar.executar(ano=ano)
