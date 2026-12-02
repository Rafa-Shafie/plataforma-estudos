"""O agendador FSRS cumpre o que a porta `Agendador` promete (ADR 0007 e ADR 0021).

As propriedades valem para qualquer sequência de respostas, e não só para exemplos.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from estudos.compartilhado.instante import InstanteSemFuso
from estudos.pratica.adaptadores.saida.agendador_fsrs import (
    FORMATO_DOS_DADOS,
    INTERVALO_MAXIMO_PADRAO_EM_DIAS,
    PASSOS_DE_APRENDIZADO_PADRAO,
    AgendadorFsrs,
    DadosDoAgendadorInvalidos,
)
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
INICIO = datetime(2026, 12, 2, 12, 0, tzinfo=SAO_PAULO)
UM_DIA = timedelta(days=1)

NOTAS = st.sampled_from(list(Nota))
SEQUENCIAS = st.lists(NOTAS, min_size=1, max_size=12)
SO_ACERTOS = st.lists(st.sampled_from([Nota.BOM, Nota.FACIL]), min_size=2, max_size=12)


def _agendador(
    *,
    retencao: float = 0.9,
    passos_de_aprendizado: tuple[timedelta, ...] = PASSOS_DE_APRENDIZADO_PADRAO,
    intervalo_maximo_em_dias: int = INTERVALO_MAXIMO_PADRAO_EM_DIAS,
    com_variacao: bool = False,
) -> AgendadorFsrs:
    return AgendadorFsrs(
        retencao_desejada=retencao,
        passos_de_aprendizado=passos_de_aprendizado,
        intervalo_maximo_em_dias=intervalo_maximo_em_dias,
        com_variacao=com_variacao,
    )


def _percorrer(
    agendador: AgendadorFsrs, notas: Sequence[Nota]
) -> list[tuple[datetime, EstadoDeAgenda]]:
    """Responde cada nota exatamente quando o card vence. Devolve (instante, agenda nova)."""
    estado: EstadoDeAgenda | None = None
    instante = INICIO
    historico: list[tuple[datetime, EstadoDeAgenda]] = []
    for nota in notas:
        estado = agendador.agendar(estado, nota, instante)
        historico.append((instante, estado))
        instante = estado.vence_em
    return historico


def _intervalos(historico: Sequence[tuple[datetime, EstadoDeAgenda]]) -> list[timedelta]:
    return [estado.vence_em - instante for instante, estado in historico]


# --- exemplos que contam a história do card -------------------------------------------------


def test_errar_um_card_novo_faz_voltar_em_minutos_na_hora_exata() -> None:
    estado = _agendador().agendar(None, Nota.ERREI, INICIO)

    assert not estado.por_dia
    assert timedelta(0) < estado.vence_em - INICIO <= timedelta(minutes=10)


def test_achar_facil_um_card_novo_ja_o_manda_para_dias() -> None:
    estado = _agendador().agendar(None, Nota.FACIL, INICIO)

    assert estado.por_dia
    assert estado.vence_em - INICIO >= UM_DIA


def test_acertar_duas_vezes_um_card_novo_o_manda_para_dias() -> None:
    primeira, segunda = (estado for _, estado in _percorrer(_agendador(), [Nota.BOM, Nota.BOM]))

    assert not primeira.por_dia  # ainda nos passos de minutos
    assert segunda.por_dia
    assert segunda.vence_em - primeira.vence_em >= UM_DIA


def test_errar_um_card_de_dias_o_faz_reaprender_em_minutos() -> None:
    historico = _percorrer(_agendador(), [Nota.FACIL, Nota.ERREI])

    assert historico[0][1].por_dia
    reaprendendo = historico[1][1]
    assert not reaprendendo.por_dia
    assert reaprendendo.vence_em - historico[1][0] <= timedelta(minutes=10)


def test_retencao_maior_agenda_a_revisao_mais_cedo() -> None:
    estado = _percorrer(_agendador(), [Nota.FACIL, Nota.BOM])[-1][1]
    quando = estado.vence_em

    com_90 = _agendador(retencao=0.9).agendar(estado, Nota.BOM, quando)
    com_97 = _agendador(retencao=0.97).agendar(estado, Nota.BOM, quando)
    com_80 = _agendador(retencao=0.8).agendar(estado, Nota.BOM, quando)

    assert com_97.vence_em < com_90.vence_em < com_80.vence_em


def test_o_intervalo_maximo_e_respeitado() -> None:
    historico = _percorrer(_agendador(intervalo_maximo_em_dias=5), [Nota.FACIL] * 6)

    assert max(_intervalos(historico)) <= timedelta(days=5)


def test_os_passos_de_minutos_sao_configuraveis() -> None:
    agendador = _agendador(passos_de_aprendizado=(timedelta(minutes=2),))

    estado = agendador.agendar(None, Nota.ERREI, INICIO)

    assert estado.vence_em - INICIO == timedelta(minutes=2)


def test_a_variacao_aleatoria_e_opcional_e_continua_valida() -> None:
    historico = _percorrer(_agendador(com_variacao=True), [Nota.FACIL, Nota.BOM, Nota.BOM])

    assert all(intervalo > timedelta(0) for intervalo in _intervalos(historico))


# --- propriedades ---------------------------------------------------------------------------


@settings(deadline=None)
@given(SEQUENCIAS)
def test_a_proxima_revisao_e_sempre_no_futuro_e_com_fuso(notas: list[Nota]) -> None:
    for instante, estado in _percorrer(_agendador(), notas):
        assert estado.vence_em > instante
        assert estado.vence_em.utcoffset() is not None


@settings(deadline=None)
@given(SO_ACERTOS)
def test_acertar_nunca_encurta_o_intervalo(notas: list[Nota]) -> None:
    intervalos = _intervalos(_percorrer(_agendador(), notas))

    assert intervalos == sorted(intervalos)


@settings(deadline=None)
@given(
    historia=st.lists(NOTAS, max_size=8),
    atraso_em_minutos=st.integers(min_value=0, max_value=60 * 24 * 90),
)
def test_nota_melhor_nunca_gera_intervalo_menor(
    historia: list[Nota], atraso_em_minutos: int
) -> None:
    agendador = _agendador()
    percurso = _percorrer(agendador, historia)
    estado = percurso[-1][1] if percurso else None
    instante = (estado.vence_em if estado else INICIO) + timedelta(minutes=atraso_em_minutos)

    intervalos = [
        agendador.agendar(estado, nota, instante).vence_em - instante
        for nota in (Nota.ERREI, Nota.DIFICIL, Nota.BOM, Nota.FACIL)
    ]

    assert intervalos == sorted(intervalos)


@settings(deadline=None)
@given(SEQUENCIAS)
def test_mesmas_respostas_dao_a_mesma_agenda(notas: list[Nota]) -> None:
    primeira = _percorrer(_agendador(), notas)
    segunda = _percorrer(_agendador(), notas)

    assert primeira == segunda


# --- dados guardados e entradas inválidas ---------------------------------------------------


def test_os_dados_guardados_levam_o_formato_e_voltam_para_o_agendador() -> None:
    estado = _agendador().agendar(None, Nota.BOM, INICIO)

    dados = json.loads(estado.dados_do_algoritmo)
    assert dados["formato"] == FORMATO_DOS_DADOS

    de_novo = _agendador().agendar(estado, Nota.BOM, estado.vence_em)
    assert de_novo.vence_em > estado.vence_em


@pytest.mark.parametrize(
    "dados",
    [
        "isto não é json",
        "[]",
        json.dumps({"formato": "outro-algoritmo", "card": {}}),
        json.dumps({"card": {}}),
        json.dumps({"formato": FORMATO_DOS_DADOS}),
        json.dumps({"formato": FORMATO_DOS_DADOS, "card": {"state": 99}}),
    ],
)
def test_dados_desconhecidos_ou_corrompidos_sao_recusados(dados: str) -> None:
    estado = EstadoDeAgenda(vence_em=INICIO, por_dia=True, dados_do_algoritmo=dados)

    with pytest.raises(DadosDoAgendadorInvalidos):
        _agendador().agendar(estado, Nota.BOM, INICIO)


def test_instante_sem_fuso_e_recusado() -> None:
    with pytest.raises(InstanteSemFuso):
        _agendador().agendar(None, Nota.BOM, datetime(2026, 12, 2, 12, 0))


@pytest.mark.parametrize("retencao", [0.0, 1.0, -0.5, 1.5])
def test_retencao_fora_do_intervalo_e_recusada(retencao: float) -> None:
    with pytest.raises(ValueError, match="entre 0 e 1"):
        AgendadorFsrs(retencao_desejada=retencao)
