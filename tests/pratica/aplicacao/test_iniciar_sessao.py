"""IniciarSessao: vencidos primeiro, novos até o limite do dia, virada às 03:00 (ADR 0018)."""

from __future__ import annotations

from datetime import datetime, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from tests.pratica.aplicacao.cenario import SAO_PAULO, Cenario


def test_sem_cards_a_sessao_e_vazia() -> None:
    sessao = Cenario().iniciar_sessao().executar()

    assert sessao.cards == ()


def test_card_ativo_nunca_respondido_aparece_como_novo() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito(), frente="O que é um heap?")

    sessao = cenario.iniciar_sessao().executar()

    [card] = sessao.novos
    assert card.card_id == card_id
    assert card.frente == "O que é um heap?"
    assert card.verso == "resposta"
    assert card.e_novo
    assert sessao.vencidos == ()


def test_o_card_traz_o_nome_do_conceito() -> None:
    cenario = Cenario()
    cenario.card_ativo(cenario.conceito(nome="Heap"))

    [card] = cenario.iniciar_sessao().executar().novos

    assert card.conceito == "Heap"


def test_novos_respeitam_o_limite_diario() -> None:
    cenario = Cenario(meta_de_novos=3)
    conceito_id = cenario.conceito()
    criados = [cenario.card_ativo(conceito_id, frente=f"p{i}") for i in range(5)]

    sessao = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in sessao.novos] == criados[:3]


def test_novos_saem_na_ordem_de_criacao() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    primeiro = cenario.card_ativo(conceito_id, frente="primeiro")
    cenario.relogio.avancar(timedelta(minutes=5))
    segundo = cenario.card_ativo(conceito_id, frente="segundo")

    sessao = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in sessao.novos] == [primeiro, segundo]


def test_card_respondido_deixa_de_ser_novo_e_nao_vence_ate_a_data() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)  # volta em 3 dias

    assert cenario.iniciar_sessao().executar().cards == ()

    cenario.relogio.avancar(timedelta(days=3))
    sessao = cenario.iniciar_sessao().executar()

    [card] = sessao.vencidos
    assert card.card_id == card_id
    assert not card.e_novo


def test_card_de_dias_ja_aparece_de_manha_no_dia_em_que_vence() -> None:
    """Como no Anki (ADR 0020): vence a partir da virada do dia, não da hora exata."""
    cenario = Cenario()  # 2 dez, 12:00
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)  # vence 5 dez, 12:00

    cenario.relogio.definir(datetime(2026, 12, 5, 2, 59, tzinfo=SAO_PAULO))  # ainda dia 4
    assert cenario.iniciar_sessao().executar().cards == ()

    cenario.relogio.definir(datetime(2026, 12, 5, 3, 0, tzinfo=SAO_PAULO))  # virou o dia 5
    assert [card.card_id for card in cenario.iniciar_sessao().executar().vencidos] == [card_id]


def test_card_de_minutos_so_aparece_na_hora_exata() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.ERREI)  # volta em 10 min

    cenario.relogio.avancar(timedelta(minutes=9, seconds=59))
    assert cenario.iniciar_sessao().executar().cards == ()

    cenario.relogio.avancar(timedelta(seconds=1))
    assert [card.card_id for card in cenario.iniciar_sessao().executar().vencidos] == [card_id]


def test_card_errado_fica_aguardando_e_a_sessao_diz_quando_volta() -> None:
    """Como no Anki (ADR 0024): o card errado volta na mesma sessão, minutos depois."""
    cenario = Cenario()  # 2 dez, 12:00
    conceito_id = cenario.conceito()
    errado = cenario.card_ativo(conceito_id, frente="errado")
    tambem_errado = cenario.card_ativo(conceito_id, frente="também errado")
    cenario.responder_card().executar(card_id=errado, nota=Nota.ERREI)  # volta 12:10
    cenario.relogio.avancar(timedelta(minutes=3))
    cenario.responder_card().executar(card_id=tambem_errado, nota=Nota.ERREI)  # volta 12:13

    sessao = cenario.iniciar_sessao().executar()

    assert sessao.cards == ()
    assert sessao.aguardando == 2
    assert sessao.proximo_vencimento == datetime(2026, 12, 2, 12, 10, tzinfo=SAO_PAULO)

    cenario.relogio.avancar(timedelta(minutes=7))  # 12:10
    depois = cenario.iniciar_sessao().executar()
    assert [card.card_id for card in depois.vencidos] == [errado]
    assert depois.aguardando == 1


def test_card_de_dias_nao_conta_como_aguardando() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)  # volta em 3 dias

    sessao = cenario.iniciar_sessao().executar()

    assert sessao.aguardando == 0
    assert sessao.proximo_vencimento is None


def test_card_errado_perto_da_virada_fica_para_o_dia_seguinte() -> None:
    cenario = Cenario(inicio=datetime(2026, 12, 3, 2, 55, tzinfo=SAO_PAULO))  # vira às 03:00
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.ERREI)  # volta 03:05

    sessao = cenario.iniciar_sessao().executar()

    assert sessao.aguardando == 0  # 03:05 já é o dia de estudo seguinte


def test_vencidos_vem_antes_dos_novos_e_do_mais_antigo_ao_mais_novo() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    vence_depois = cenario.card_ativo(conceito_id, frente="vence depois")
    vence_antes = cenario.card_ativo(conceito_id, frente="vence antes")
    novo = cenario.card_ativo(conceito_id, frente="novo")
    cenario.responder_card().executar(card_id=vence_depois, nota=Nota.FACIL)  # +7 dias
    cenario.responder_card().executar(card_id=vence_antes, nota=Nota.DIFICIL)  # +1 dia
    cenario.relogio.avancar(timedelta(days=8))

    sessao = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in sessao.cards] == [vence_antes, vence_depois, novo]


def test_limite_de_novos_nunca_corta_cards_vencidos() -> None:
    cenario = Cenario(meta_de_novos=10)
    conceito_id = cenario.conceito()
    cards = [cenario.card_ativo(conceito_id, frente=f"p{i}") for i in range(4)]
    for card_id in cards:
        cenario.responder_card().executar(card_id=card_id, nota=Nota.DIFICIL)
    cenario.relogio.avancar(timedelta(days=2))
    cenario.mudar_meta_de_novos(0)

    sessao = cenario.iniciar_sessao().executar()

    assert len(sessao.vencidos) == 4
    assert sessao.novos == ()


def test_responder_um_novo_consome_o_limite_do_dia() -> None:
    cenario = Cenario(meta_de_novos=2)
    conceito_id = cenario.conceito()
    primeiro, _, terceiro = (cenario.card_ativo(conceito_id, frente=f"p{i}") for i in range(3))

    cenario.responder_card().executar(card_id=primeiro, nota=Nota.BOM)
    sessao = cenario.iniciar_sessao().executar()

    assert len(sessao.novos) == 1
    assert terceiro not in [card.card_id for card in sessao.novos]


def test_rever_um_card_ja_conhecido_nao_consome_o_limite() -> None:
    cenario = Cenario(meta_de_novos=1)
    conceito_id = cenario.conceito()
    conhecido = cenario.card_ativo(conceito_id, frente="conhecido")
    cenario.responder_card().executar(card_id=conhecido, nota=Nota.ERREI)  # volta em 10 min
    cenario.relogio.avancar(timedelta(days=1))
    cenario.card_ativo(conceito_id, frente="novo de hoje")

    cenario.responder_card().executar(card_id=conhecido, nota=Nota.BOM)  # revisão, não é nova
    sessao = cenario.iniciar_sessao().executar()

    assert len(sessao.novos) == 1


def test_limite_zero_nao_libera_novos() -> None:
    cenario = Cenario(meta_de_novos=0)
    cenario.card_ativo(cenario.conceito())

    assert cenario.iniciar_sessao().executar().novos == ()


def test_o_limite_renova_na_virada_das_03h() -> None:
    cenario = Cenario(
        meta_de_novos=1,
        inicio=datetime(2026, 12, 3, 2, 50, tzinfo=SAO_PAULO),
    )
    conceito_id = cenario.conceito()
    primeiro = cenario.card_ativo(conceito_id, frente="p1")
    segundo = cenario.card_ativo(conceito_id, frente="p2")

    cenario.responder_card().executar(card_id=primeiro, nota=Nota.DIFICIL)  # 02:50, dia 2

    cenario.relogio.definir(datetime(2026, 12, 3, 2, 59, tzinfo=SAO_PAULO))
    assert cenario.iniciar_sessao().executar().novos == ()  # ainda é o mesmo dia de estudo

    cenario.relogio.definir(datetime(2026, 12, 3, 3, 0, tzinfo=SAO_PAULO))
    sessao = cenario.iniciar_sessao().executar()  # dia novo: o limite voltou

    assert [card.card_id for card in sessao.novos] == [segundo]


def test_sessao_informa_o_dia_de_estudo() -> None:
    cenario = Cenario(inicio=datetime(2026, 12, 3, 1, 0, tzinfo=SAO_PAULO))

    sessao = cenario.iniciar_sessao().executar()

    assert sessao.dia_de_estudo == datetime(2026, 12, 2, tzinfo=SAO_PAULO).date()


@settings(max_examples=60, deadline=None)
@given(
    limite=st.integers(min_value=0, max_value=12),
    total=st.integers(min_value=0, max_value=12),
    respondidos=st.integers(min_value=0, max_value=12),
)
def test_novos_oferecidos_nunca_passam_do_que_resta_do_limite(
    limite: int, total: int, respondidos: int
) -> None:
    respondidos = min(respondidos, total)
    cenario = Cenario(meta_de_novos=limite)
    conceito_id = cenario.conceito()
    cards: list[CardId] = [cenario.card_ativo(conceito_id, frente=f"p{i}") for i in range(total)]
    for card_id in cards[:respondidos]:
        cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    sessao = cenario.iniciar_sessao().executar()

    esperado = min(total - respondidos, max(0, limite - respondidos))
    assert len(sessao.novos) == esperado


def _com_a_meta_cumprida(*, meta: int = 1, cards: int = 4) -> tuple[Cenario, list[CardId]]:
    cenario = Cenario(meta_de_novos=meta)
    conceito_id = cenario.conceito()
    criados = [cenario.card_ativo(conceito_id, frente=f"p{i}") for i in range(cards)]
    for card_id in criados[:meta]:
        cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    return cenario, criados


def test_cumprida_a_meta_a_sessao_avisa_que_ha_mais_novos() -> None:
    cenario, _ = _com_a_meta_cumprida()

    sessao = cenario.iniciar_sessao().executar()

    assert sessao.novos == ()
    assert (sessao.novos_hoje, sessao.meta_de_novos, sessao.ha_mais_novos) == (1, 1, True)


def test_continuar_traz_um_card_novo_por_vez_sem_teto() -> None:
    cenario, criados = _com_a_meta_cumprida()

    for proximo in criados[1:]:
        [card] = cenario.iniciar_sessao().executar(continuar=True).novos
        assert card.card_id == proximo
        cenario.responder_card().executar(card_id=card.card_id, nota=Nota.BOM)

    sessao = cenario.iniciar_sessao().executar(continuar=True)
    assert sessao.novos == ()
    assert (sessao.novos_hoje, sessao.ha_mais_novos) == (4, False)


def test_antes_da_meta_continuar_nao_muda_nada() -> None:
    cenario = Cenario(meta_de_novos=3)
    conceito_id = cenario.conceito()
    criados = [cenario.card_ativo(conceito_id, frente=f"p{i}") for i in range(5)]

    sessao = cenario.iniciar_sessao().executar(continuar=True)

    assert [card.card_id for card in sessao.novos] == criados[:3]
    assert (sessao.novos_hoje, sessao.ha_mais_novos) == (0, True)


def test_sem_card_novo_sobrando_nao_ha_o_que_continuar() -> None:
    cenario, _ = _com_a_meta_cumprida(cards=1)

    assert not cenario.iniciar_sessao().executar().ha_mais_novos
