"""A retrospectiva do ano (ADR 0049): o que o ano teve, por mês, e onde foi melhor ou pior."""

from __future__ import annotations

from datetime import UTC, date, datetime

from estudos.avaliacao.dominio.progresso import Faixa, Volume
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from tests.avaliacao.aplicacao.cenario import HEAP, TCP, Cenario


def test_so_conta_o_ano_pedido_e_separa_por_mes() -> None:
    cenario = Cenario()
    cenario.responder(1, dia=date(2025, 12, 31))
    cenario.responder(2, dia=date(2026, 1, 5), era_nova=True)
    cenario.responder(2, dia=date(2026, 1, 5))
    cenario.responder(3, dia=date(2026, 12, 14), era_nova=True)

    retro = cenario.retrospectiva(2026)

    assert retro.volume == Volume(respostas=3, cards=2, novos=2)
    assert (retro.dias_com_revisao, retro.primeiro_dia, retro.ultimo_dia) == (
        2,
        date(2026, 1, 5),
        date(2026, 12, 14),
    )
    assert len(retro.meses) == 12
    assert [(m.mes, m.respostas, m.cards) for m in retro.meses if m.respostas] == [
        (1, 2, 1),
        (12, 1, 1),
    ]


def test_so_esta_na_epoca_de_15_de_dezembro_a_15_de_janeiro() -> None:
    cenario = Cenario()  # o relógio marca 16/12/2026

    assert cenario.retrospectiva(2026).em_epoca is True
    assert cenario.retrospectiva(2025).em_epoca is False

    cenario.relogio.definir(datetime(2027, 1, 5, 12, tzinfo=UTC))
    assert cenario.retrospectiva().ano == 2026

    cenario.relogio.definir(datetime(2027, 6, 5, 12, tzinfo=UTC))
    assert (cenario.retrospectiva().ano, cenario.retrospectiva().em_epoca) == (2027, False)


def test_onde_foi_melhor_e_onde_pede_atencao_ignoram_pouco_dado() -> None:
    cenario = Cenario()
    for card in range(1, 6):
        cenario.responder(card, Nota.BOM, conceito=HEAP)  # 5 de 5: bem
    for card in range(6, 11):
        cenario.responder(card, Nota.ERREI, conceito=TCP)  # 0 de 5: mal
    cenario.responder(11, Nota.ERREI, conceito=TCP)  # fica fora: já conta na mesma área

    retro = cenario.retrospectiva(2026)

    assert [a.area for a in retro.onde_foi_melhor] == ["Árvores"]
    assert [(a.area, a.aproveitamento.faixa) for a in retro.pede_atencao] == [("Redes", Faixa.MAL)]
    assert retro.conceitos_revisados == 2


def test_confianca_do_ano_e_os_enganos_contados() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.ERREI, confianca=Confianca.CERTEZA)
    cenario.responder(2, Nota.BOM, confianca=Confianca.CHUTANDO)
    cenario.responder(3, Nota.BOM, confianca=Confianca.CHUTANDO)
    cenario.responder(4, Nota.ERREI, dia=date(2025, 12, 1), confianca=Confianca.SEGURO)

    retro = cenario.retrospectiva(2026)

    assert (retro.achava_que_sabia, retro.achava_que_nao) == (1, 2)
    assert [(c.confianca, c.aproveitamento.respostas) for c in retro.confianca] == [
        (Confianca.CHUTANDO, 2),
        (Confianca.TALVEZ, 0),
        (Confianca.SEGURO, 0),
        (Confianca.CERTEZA, 1),
    ]


def test_ano_sem_respostas() -> None:
    retro = Cenario().retrospectiva(2026)

    assert retro.volume == Volume(respostas=0, cards=0, novos=0)
    assert (retro.primeiro_dia, retro.ultimo_dia, retro.dias_com_revisao) == (None, None, 0)
    assert (retro.onde_foi_melhor, retro.pede_atencao) == ((), ())
