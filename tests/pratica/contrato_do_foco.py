"""Contrato do repositório do foco (ADR 0059): o fake e o Postgres iguais."""

from __future__ import annotations

from estudos.pratica.aplicacao.portas import RepositorioDoFoco
from estudos.pratica.dominio.foco import Foco


class ContratoDoFoco:
    def test_sem_nada_guardado_o_foco_e_vazio(self, foco: RepositorioDoFoco) -> None:
        assert foco.obter() == Foco()

    def test_incluir_duas_vezes_nao_duplica(self, foco: RepositorioDoFoco) -> None:
        foco.incluir("Redes")
        foco.incluir("Redes")
        foco.incluir("Banco de Dados")

        assert foco.obter() == Foco(areas=frozenset({"Redes", "Banco de Dados"}))

    def test_retirar_so_mexe_na_area_pedida(self, foco: RepositorioDoFoco) -> None:
        foco.incluir("Redes")
        foco.incluir("Banco de Dados")

        foco.retirar("Redes")
        foco.retirar("nunca esteve")

        assert foco.obter() == Foco(areas=frozenset({"Banco de Dados"}))
