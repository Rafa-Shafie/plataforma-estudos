"""Contrato das metas por espaço (ADR 0064): o fake e o Postgres iguais."""

from __future__ import annotations

from uuid import UUID

from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.pratica.aplicacao.portas import RepositorioDeMetas

UM, OUTRO = EspacoId(UUID(int=1)), EspacoId(UUID(int=2))


class ContratoDasMetas:
    def test_sem_nada_guardado_vem_vazio(self, metas: RepositorioDeMetas) -> None:
        assert metas.obter() == {}

    def test_salvar_de_novo_substitui_so_a_daquele_espaco(self, metas: RepositorioDeMetas) -> None:
        metas.salvar(UM, 10)
        metas.salvar(OUTRO, 5)
        metas.salvar(UM, 0)

        assert metas.obter() == {UM: 0, OUTRO: 5}
