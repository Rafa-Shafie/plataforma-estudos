"""A aprovação automática no Postgres: duas chamadas ao mesmo tempo não duplicam (ADR 0042)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import time

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from estudos.ingestao.aplicacao.registrar_despejo import ConceitoNovoDoDespejo
from estudos.plataforma.composicao import Aplicacao, CasosDeUso
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.contratos.card import CardProposto, OrigemDoCard
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao

HEAP = CardProposto(frente="O que é um heap?", verso="Uma árvore.")


def _aplicacao(fabrica: sessionmaker[Session]) -> Aplicacao:
    return Aplicacao(
        fabrica=fabrica,
        relogio=RelogioFixo(MEIO_DIA),
        ids=GeradorDeIdsSequencial(),
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            limite_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
    )


def _ao_mesmo_tempo(
    aplicacao: Aplicacao,
    primeiro: Callable[[CasosDeUso], object],
    segundo: Callable[[CasosDeUso], object],
) -> None:
    """Faz o primeiro pedido e, antes de confirmá-lo, solta o segundo, que tem de esperar."""
    terminou = threading.Event()
    falhas: list[BaseException] = []

    def rodar() -> None:
        try:
            with aplicacao.transacao() as casos:
                segundo(casos)
        except BaseException as erro:  # repassado ao teste, que roda em outra thread
            falhas.append(erro)
        terminou.set()

    outra = threading.Thread(target=rodar)
    with aplicacao.transacao() as casos:
        primeiro(casos)
        outra.start()
        assert not terminou.wait(timeout=1.0), "o segundo pedido não esperou o primeiro"
    outra.join(timeout=30)
    assert terminou.is_set()
    assert not falhas, falhas


def _contar(fabrica: sessionmaker[Session], tabela: str) -> int:
    with fabrica() as sessao:
        return int(sessao.execute(text(f"select count(*) from {tabela}")).scalar_one())


def test_o_mesmo_card_pedido_duas_vezes_ao_mesmo_tempo_entra_uma_vez(
    fabrica: sessionmaker[Session],
) -> None:
    aplicacao = _aplicacao(fabrica)
    with aplicacao.transacao() as casos:
        casos.mudar_aprovacao_automatica().executar(ligada=True)
        conceito = casos.propor_conceito().executar(nome="Heap", area=None)

    def pedir(casos: CasosDeUso) -> object:
        return casos.propor_cards_sem_repetir().executar(
            conceito_id=conceito, cards=[HEAP], origem=OrigemDoCard.ASSISTENTE
        )

    _ao_mesmo_tempo(aplicacao, pedir, pedir)

    assert _contar(fabrica, "pratica.card") == 1


def test_dois_despejos_ao_mesmo_tempo_nao_duplicam_o_conceito(
    fabrica: sessionmaker[Session],
) -> None:
    aplicacao = _aplicacao(fabrica)
    novo = ConceitoNovoDoDespejo(nome="Heap", cards=(HEAP,))

    def despejar(texto: str) -> Callable[[CasosDeUso], object]:
        return lambda casos: casos.registrar_despejo().executar(texto=texto, conceitos_novos=[novo])

    _ao_mesmo_tempo(aplicacao, despejar("aula de hoje"), despejar("a mesma aula, de novo"))

    assert _contar(fabrica, "conhecimento.conceito") == 1
    assert _contar(fabrica, "pratica.card") == 1
