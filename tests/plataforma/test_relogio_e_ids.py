"""As implementações de produção das portas Relogio e GeradorDeIds."""

from __future__ import annotations

from datetime import timedelta

from estudos.plataforma.relogio_e_ids import GeradorDeIdsAleatorios, RelogioDoSistema


def test_o_relogio_do_sistema_devolve_um_instante_com_fuso_e_que_anda() -> None:
    relogio = RelogioDoSistema()

    primeiro = relogio.agora()
    segundo = relogio.agora()

    assert primeiro.utcoffset() == timedelta(0)
    assert segundo >= primeiro


def test_o_gerador_nunca_repete_um_id() -> None:
    gerador = GeradorDeIdsAleatorios()

    assert len({gerador.novo() for _ in range(100)}) == 100
