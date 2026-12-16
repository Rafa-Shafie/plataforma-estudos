"""A prévia do FSRS: o que cada nota daria, sem mexer em nada (ADR 0032)."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.contratos.nota import Nota

INICIO = datetime(2026, 12, 2, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))


def test_a_previa_de_cada_nota_e_igual_ao_que_agendar_daria() -> None:
    agendador = AgendadorFsrs(retencao_desejada=0.9)
    primeira = agendador.agendar(None, Nota.BOM, INICIO)
    depois = INICIO + timedelta(days=1)

    previa = agendador.previa(primeira, depois)

    assert set(previa) == set(Nota)
    for nota in Nota:
        assert previa[nota] == agendador.agendar(primeira, nota, depois)


def test_card_novo_tem_passos_curtos_e_a_nota_facil_pula_para_dias() -> None:
    previa = AgendadorFsrs(retencao_desejada=0.9).previa(None, INICIO)

    assert previa[Nota.ERREI].vence_em - INICIO == timedelta(minutes=1)
    assert previa[Nota.BOM].vence_em - INICIO == timedelta(minutes=10)
    assert previa[Nota.FACIL].vence_em - INICIO >= timedelta(days=1)


def test_as_notas_mais_altas_nunca_deixam_para_antes() -> None:
    agendador = AgendadorFsrs(retencao_desejada=0.9)
    revisado = agendador.agendar(agendador.agendar(None, Nota.FACIL, INICIO), Nota.BOM, INICIO)
    depois = revisado.vence_em

    previa = agendador.previa(revisado, depois)

    prazos = [previa[nota].vence_em for nota in (Nota.ERREI, Nota.DIFICIL, Nota.BOM, Nota.FACIL)]
    assert prazos == sorted(prazos)
