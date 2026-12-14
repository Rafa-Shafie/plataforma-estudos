"""O Progresso: o que entra no modelo de leitura e o que a tela recebe (ADR 0049)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from uuid import UUID

from estudos.avaliacao.aplicacao.consultar_progresso import ConsultarProgresso, Progresso
from estudos.avaliacao.aplicacao.portas import RevisaoPublicada
from estudos.avaliacao.dominio.progresso import Faixa, Recorte, Volume
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoRegistrada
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
                ),
            )
        )

    def progresso(self, recorte: Recorte = Recorte.MES) -> Progresso:
        consultar = ConsultarProgresso(
            publicadas=self.revisoes,
            respostas=self.respostas,
            conceitos=self.conceitos,
            cards=self.cards,
            relogio=self.relogio,
            calendario=ParametrosDeRevisao(
                meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
            ),
            meta_de_novos=10,
        )
        return consultar.executar(recorte=recorte)


def test_sem_nada_respondido() -> None:
    progresso = Cenario().progresso()

    assert (progresso.hoje, progresso.meta_de_novos) == (HOJE, 10)
    assert progresso.volumes.ano == Volume(respostas=0, cards=0, novos=0)
    assert progresso.geral.faixa is Faixa.DADOS_INSUFICIENTES
    assert (progresso.areas, progresso.conceitos) == ((), ())
    assert progresso.achava_que_sabia.total == 0


def test_o_modelo_de_leitura_nao_duplica_e_pega_o_que_chegou_atrasado() -> None:
    cenario = Cenario()
    cenario.responder(1, posicao=2)
    cenario.progresso()

    # Uma transação mais lenta confirma a posição 1 depois de a 2 já ter sido lida.
    cenario.responder(2, posicao=1)
    cenario.progresso()

    assert cenario.progresso().volumes.hoje == Volume(respostas=2, cards=2, novos=0)


def test_o_volume_por_hoje_semana_mes_ano_e_os_ultimos_dias() -> None:
    cenario = Cenario()
    cenario.responder(1, era_nova=True)
    cenario.responder(1, Nota.ERREI)
    cenario.responder(2, dia=date(2026, 12, 14))  # segunda da mesma semana
    cenario.responder(3, dia=date(2026, 12, 13))  # domingo, semana anterior
    cenario.responder(4, dia=date(2026, 11, 30))
    cenario.responder(5, dia=date(2025, 12, 31))

    progresso = cenario.progresso()

    assert progresso.volumes.hoje == Volume(respostas=2, cards=1, novos=1)
    assert progresso.volumes.semana == Volume(respostas=3, cards=2, novos=1)
    assert progresso.volumes.mes == Volume(respostas=4, cards=3, novos=1)
    assert progresso.volumes.ano == Volume(respostas=5, cards=4, novos=1)
    assert len(progresso.ultimos_dias) == 14
    assert [d.dia for d in progresso.ultimos_dias][::13] == [date(2026, 12, 3), HOJE]
    assert [(d.respostas, d.cards) for d in progresso.ultimos_dias[-3:]] == [
        (1, 1),
        (0, 0),
        (2, 1),
    ]


def test_o_recorte_filtra_notas_e_aproveitamento() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.ERREI, dia=date(2026, 11, 30))
    cenario.responder(2, Nota.FACIL)

    do_mes = cenario.progresso(Recorte.MES)
    de_tudo = cenario.progresso(Recorte.TUDO)

    assert (do_mes.geral.acertos, do_mes.geral.respostas) == (1, 1)
    assert (de_tudo.geral.acertos, de_tudo.geral.respostas) == (1, 2)
    assert do_mes.notas == {Nota.ERREI: 0, Nota.DIFICIL: 0, Nota.BOM: 0, Nota.FACIL: 1}


def test_areas_e_conceitos_vem_do_pior_para_o_melhor() -> None:
    cenario = Cenario()
    for card in range(1, 6):
        cenario.responder(card, Nota.BOM, conceito=HEAP)
    for card in range(6, 11):
        cenario.responder(card, Nota.ERREI, conceito=TCP)
        cenario.responder(card, Nota.BOM, conceito=TCP)  # repetição: não conta

    progresso = cenario.progresso()

    assert [(a.area, a.aproveitamento.faixa) for a in progresso.areas] == [
        ("Redes", Faixa.MAL),
        ("Árvores", Faixa.BEM),
    ]
    assert [(c.nome, c.area, c.aproveitamento.percentual) for c in progresso.conceitos] == [
        ("TCP", "Redes", 0),
        ("Heap", "Árvores", 100),
    ]
    assert progresso.notas[Nota.BOM] == 10


def test_confianca_e_os_enganos_usam_so_a_primeira_resposta() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.ERREI, confianca=Confianca.CERTEZA)
    cenario.responder(1, Nota.BOM, confianca=Confianca.CERTEZA)
    cenario.responder(2, Nota.BOM, confianca=Confianca.CHUTANDO, conceito=TCP)
    cenario.responder(3, Nota.BOM, confianca=Confianca.SEGURO)
    cenario.responder(4, Nota.ERREI)

    progresso = cenario.progresso()

    assert [
        (c.confianca, c.aproveitamento.acertos, c.aproveitamento.respostas)
        for c in progresso.confianca
    ] == [
        (Confianca.CHUTANDO, 1, 1),
        (Confianca.TALVEZ, 0, 0),
        (Confianca.SEGURO, 1, 1),
        (Confianca.CERTEZA, 0, 1),
    ]
    assert progresso.sem_confianca == 1
    [sabia] = progresso.achava_que_sabia.itens
    assert (sabia.frente, sabia.conceito, sabia.confianca) == (
        "Pergunta 1",
        "Heap",
        Confianca.CERTEZA,
    )
    [nao_sabia] = progresso.achava_que_nao.itens
    assert (nao_sabia.frente, nao_sabia.conceito) == ("Pergunta 2", "TCP")


def test_os_enganos_mostram_os_20_mais_recentes_e_contam_todos() -> None:
    cenario = Cenario()
    for card in range(1, 26):
        cenario.responder(card, Nota.ERREI, confianca=Confianca.SEGURO)

    enganos = cenario.progresso().achava_que_sabia

    assert (enganos.total, len(enganos.itens)) == (25, 20)
    assert [e.frente for e in enganos.itens[:2]] == ["Pergunta 25", "Pergunta 24"]
