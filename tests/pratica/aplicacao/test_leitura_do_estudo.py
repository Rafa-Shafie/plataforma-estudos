"""As consultas de leitura: o que revisar, o que foi feito e o resumo (ADR 0043)."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

import pytest

from estudos.compartilhado.periodo import PeriodoInvalido
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.consultar_historico import ConsultarHistorico
from estudos.pratica.aplicacao.consultar_revisoes import ConsultarRevisoes
from estudos.pratica.aplicacao.resumir_estudo import ResumirEstudo
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Aprovacao, Aprovador, SituacaoDoCard
from estudos.pratica.dominio.revisao import Revisao
from tests.pratica.aplicacao.cenario import MEIO_DIA, Cenario
from tests.pratica.contrato_repositorios import um_card, uma_agenda

HOJE = date(2026, 12, 2)
HEAP = ConceitoId(UUID(int=501))
DNS = ConceitoId(UUID(int=502))


def _cenario(*, meta_de_novos: int = 10) -> Cenario:
    """Heap (Árvores): um vencido ontem e um novo. DNS (Redes): um para depois de amanhã,
    um novo e um ainda proposto."""
    cenario = Cenario(meta_de_novos=meta_de_novos)
    aprovado = SituacaoDeAprovacao.APROVADO
    cenario.conceitos.definir(HEAP, aprovado, nome="Heap", area="Árvores")
    cenario.conceitos.definir(DNS, aprovado, nome="DNS", area="Redes")
    ontem = MEIO_DIA - timedelta(days=1)
    em_dois_dias = MEIO_DIA + timedelta(days=2)
    for card in (
        um_card(1, conceito_id=HEAP, agenda=uma_agenda(ontem, por_dia=True)),
        um_card(2, conceito_id=HEAP),
        um_card(3, conceito_id=DNS, agenda=uma_agenda(em_dois_dias, por_dia=True)),
        um_card(4, conceito_id=DNS),
        um_card(5, conceito_id=DNS, situacao=SituacaoDoCard.PROPOSTO),
    ):
        cenario.cards.salvar(card)
    return cenario


def _revisao(cenario: Cenario, numero: int, nota: Nota, *, card: int = 1, ha_dias: int = 0) -> None:
    conceito = HEAP if card in (1, 2) else DNS
    cenario.revisoes.registrar(
        Revisao(
            id=RevisaoId(UUID(int=900 + numero)),
            card_id=CardId(UUID(int=card)),
            conceito_id=conceito,
            nota=nota,
            revisada_em=MEIO_DIA - timedelta(days=ha_dias) + timedelta(minutes=numero),
            dia_de_estudo=HOJE - timedelta(days=ha_dias),
            era_nova=numero == 1,
        )
    )


def _revisoes(cenario: Cenario) -> ConsultarRevisoes:
    return ConsultarRevisoes(
        cards=cenario.cards,
        revisoes=cenario.revisoes,
        conceitos=cenario.conceitos,
        foco=cenario.foco,
        cursos=cenario.cursos,
        relogio=cenario.relogio,
        parametros=cenario.parametros,
    )


def _historico(cenario: Cenario) -> ConsultarHistorico:
    return ConsultarHistorico(
        revisoes=cenario.revisoes,
        conceitos=cenario.conceitos,
        relogio=cenario.relogio,
        parametros=cenario.parametros,
    )


def _resumo(cenario: Cenario) -> ResumirEstudo:
    return ResumirEstudo(
        cards=cenario.cards,
        revisoes=cenario.revisoes,
        conceitos=cenario.conceitos,
        relogio=cenario.relogio,
        parametros=cenario.parametros,
    )


# ------------------------------------------------------------------ o que revisar


def test_conta_vencidos_novos_e_o_que_esta_agendado_sem_o_que_ainda_e_proposta() -> None:
    panorama = _revisoes(_cenario()).executar(dias=3)

    assert (panorama.vencidos, panorama.novos_na_fila, panorama.novos_disponiveis_hoje) == (1, 2, 2)
    assert [(d.dia_de_estudo.day, d.cards) for d in panorama.proximos_dias] == [
        (3, 0),
        (4, 1),
        (5, 0),
    ]
    # O vencido vem primeiro; quem só tem novo vem depois.
    assert [(c.nome, c.vencidos, c.novos_na_fila) for c in panorama.conceitos] == [
        ("Heap", 1, 1),
        ("DNS", 0, 1),
    ]
    assert panorama.conceitos[0].vencido_desde == HOJE - timedelta(days=1)


def test_filtra_por_area_sem_ligar_para_acento_nem_por_conceito() -> None:
    cenario = _cenario()

    por_area = _revisoes(cenario).executar(area="arvores")
    por_conceito = _revisoes(cenario).executar(conceito_id=DNS)

    assert [c.nome for c in por_area.conceitos] == ["Heap"]
    assert (por_conceito.vencidos, por_conceito.novos_na_fila) == (0, 1)


def test_novos_de_hoje_descontam_o_que_ja_foi_iniciado() -> None:
    cenario = _cenario(meta_de_novos=2)
    _revisao(cenario, 1, Nota.BOM)  # a primeira resposta de um card novo, hoje

    panorama = _revisoes(cenario).executar()

    assert (panorama.feitas_hoje, panorama.novos_disponiveis_hoje) == (1, 1)


def test_recusa_dias_demais() -> None:
    with pytest.raises(PeriodoInvalido):
        _revisoes(_cenario()).executar(dias=61)


# ------------------------------------------------------------------ o que foi feito


def test_o_historico_traz_id_instante_e_nota_dos_ultimos_sete_dias() -> None:
    cenario = _cenario()
    _revisao(cenario, 1, Nota.ERREI)
    _revisao(cenario, 2, Nota.BOM, card=3, ha_dias=10)

    historico = _historico(cenario).executar()

    [feita] = historico.revisoes.itens
    assert (feita.revisao_id.int, feita.conceito, feita.nota) == (901, "Heap", Nota.ERREI)
    assert feita.revisada_em == MEIO_DIA + timedelta(minutes=1)
    assert historico.historico_desde == HOJE - timedelta(days=10)


def test_sem_nenhuma_revisao_nao_ha_data_de_inicio_nem_dias_zerados() -> None:
    cenario = _cenario()

    assert _historico(cenario).executar().historico_desde is None
    assert _resumo(cenario).executar().por_dia == ()


def test_o_resumo_conta_por_nota_e_so_mostra_dias_desde_que_ha_historico() -> None:
    cenario = _cenario()
    _revisao(cenario, 1, Nota.ERREI, ha_dias=2)
    _revisao(cenario, 2, Nota.DIFICIL)
    _revisao(cenario, 3, Nota.BOM, card=3)

    resumo = _resumo(cenario).executar()

    assert resumo.por_nota == {Nota.ERREI: 1, Nota.DIFICIL: 1, Nota.BOM: 1, Nota.FACIL: 0}
    assert [(d.dia_de_estudo.day, d.revisoes) for d in resumo.por_dia] == [(30, 1), (1, 0), (2, 2)]
    assert [(a.area, a.revisoes) for a in resumo.por_area] == [("Árvores", 2), ("Redes", 1)]
    # Só quem teve "errei" ou "difícil".
    assert [(c.nome, c.errei, c.dificil) for c in resumo.conceitos_com_mais_dificuldade] == [
        ("Heap", 1, 1)
    ]
    [card] = resumo.cards_com_mais_dificuldade
    assert (card.frente, card.errei, card.dificil) == ("p1", 1, 1)
    assert not hasattr(card, "verso")
    assert (resumo.cards.ativos, resumo.cards.esperando_aprovacao) == (4, 1)


def test_ler_nao_muda_nada() -> None:
    cenario = _cenario()
    _revisao(cenario, 1, Nota.ERREI)
    antes = [(c.id, c.situacao, c.agenda) for c in cenario.cards.todos()]

    _revisoes(cenario).executar()
    _historico(cenario).executar()
    _resumo(cenario).executar()

    assert [(c.id, c.situacao, c.agenda) for c in cenario.cards.todos()] == antes
    assert len(cenario.revisoes.revisoes) == 1
    assert cenario.publicador.eventos == []


def test_o_resumo_conta_quem_passou_a_valer_no_periodo_e_por_quem() -> None:
    cenario = _cenario()
    ha_um_mes = MEIO_DIA - timedelta(days=30)
    entradas = (
        (6, MEIO_DIA, Aprovador.POLITICA),
        (7, MEIO_DIA, Aprovador.RAFAEL),
        (8, MEIO_DIA, Aprovador.LOTE),
        (9, MEIO_DIA, Aprovador.POLITICA),
        (10, ha_um_mes, Aprovador.POLITICA),
    )
    for numero, quando, quem in entradas:
        card = um_card(numero, conceito_id=HEAP, situacao=SituacaoDoCard.PROPOSTO)
        card.aprovar(Aprovacao(quando, quem))
        if numero == 9:
            card.suspender()
        cenario.cards.salvar(card)

    resumo = _resumo(cenario).executar()

    # O 9 entrou sozinho e depois saiu da revisão: continua contando como entrada.
    assert (resumo.entraram.pela_politica, resumo.entraram.pelo_rafael) == (2, 2)
