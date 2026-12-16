"""Uma resposta desfeita não conta no Progresso nem na Retrospectiva (ADR 0032)."""

from __future__ import annotations

from estudos.avaliacao.dominio.progresso import Volume
from estudos.pratica.contratos.nota import Nota
from tests.avaliacao.aplicacao.cenario import Cenario


def test_a_resposta_desfeita_nao_entra_no_volume() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.BOM, era_nova=True, revisao=11)
    cenario.responder(2, Nota.ERREI, revisao=12)
    cenario.desfazer(2, revisao=12)

    progresso = cenario.progresso()

    assert progresso.volumes.hoje == Volume(respostas=1, cards=1, novos=1)
    assert progresso.volumes.ano == Volume(respostas=1, cards=1, novos=1)


def test_a_resposta_desfeita_nao_entra_no_aproveitamento_nem_na_retrospectiva() -> None:
    cenario = Cenario()
    for numero in range(1, 6):
        cenario.responder(numero, Nota.BOM, revisao=numero)
    cenario.responder(6, Nota.ERREI, revisao=60)
    cenario.desfazer(6, revisao=60)

    assert cenario.progresso().geral.respostas == 5
    retrospectiva = cenario.retrospectiva(2026)
    assert retrospectiva.volume == Volume(respostas=5, cards=5, novos=0)
    assert retrospectiva.dias_com_revisao == 1


def test_um_dia_so_com_resposta_desfeita_nao_e_dia_com_revisao() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.BOM, revisao=11)
    cenario.desfazer(1, revisao=11)

    assert cenario.retrospectiva(2026).dias_com_revisao == 0


def test_a_anulacao_vale_mesmo_vinda_num_lote_depois() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.BOM, revisao=11)
    assert cenario.progresso().volumes.hoje.respostas == 1

    cenario.desfazer(1, revisao=11)

    assert cenario.progresso().volumes.hoje.respostas == 0
    assert cenario.progresso().volumes.hoje.respostas == 0  # reler não muda


def test_responder_o_mesmo_card_de_novo_depois_de_desfazer_conta_a_nova_resposta() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.ERREI, revisao=11)
    cenario.desfazer(1, revisao=11)
    cenario.responder(1, Nota.BOM, revisao=12)

    progresso = cenario.progresso()

    assert progresso.volumes.hoje == Volume(respostas=1, cards=1, novos=0)
    assert progresso.geral.respostas == 1
