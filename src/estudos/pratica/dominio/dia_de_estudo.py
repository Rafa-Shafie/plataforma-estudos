"""O dia de estudo: o dia só vira na hora de virada (ex.: 03:00), não à meia-noite."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, tzinfo

from estudos.compartilhado.instante import exigir_fuso


def dia_de_estudo(instante: datetime, *, fuso: tzinfo, virada: time) -> date:
    """Em que dia de estudo cai o instante, no fuso do Rafael.

    Com virada às 03:00, uma resposta às 02:59 ainda é do dia anterior e às 03:00 já é do novo.
    """
    exigir_fuso(instante)
    local = instante.astimezone(fuso)
    deslocamento = timedelta(
        hours=virada.hour,
        minutes=virada.minute,
        seconds=virada.second,
        microseconds=virada.microsecond,
    )
    return (local - deslocamento).date()


def fim_do_dia_de_estudo(instante: datetime, *, fuso: tzinfo, virada: time) -> datetime:
    """O instante em que o dia de estudo de `instante` termina (a virada do dia seguinte)."""
    proximo_dia = dia_de_estudo(instante, fuso=fuso, virada=virada) + timedelta(days=1)
    return datetime.combine(proximo_dia, virada, tzinfo=fuso)
