"""Contrato do repositório de espaços (ADR 0064): o fake e o Postgres iguais."""

from __future__ import annotations

from uuid import UUID

from estudos.conhecimento.aplicacao.portas import RepositorioDeEspacos
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.espaco import Espaco

INGLES = Espaco(id=EspacoId(UUID(int=2)), nome="Inglês", ordem=2)
IA = Espaco(id=EspacoId(UUID(int=1)), nome="IA", ordem=2)


class ContratoDosEspacos:
    def test_ja_nasce_com_um_espaco_padrao_sem_area(self, espacos: RepositorioDeEspacos) -> None:
        [padrao] = espacos.listar()

        assert padrao.padrao
        assert espacos.areas() == {}

    def test_lista_na_ordem_com_empate_pelo_id(self, espacos: RepositorioDeEspacos) -> None:
        [padrao] = espacos.listar()
        espacos.salvar(INGLES)
        espacos.salvar(IA)

        assert espacos.listar() == [padrao, IA, INGLES]

        espacos.salvar(INGLES.na_posicao(1).com_nome("English"))
        assert [espaco.nome for espaco in espacos.listar()] == [padrao.nome, "English", "IA"]

    def test_uma_area_e_de_um_espaco_so(self, espacos: RepositorioDeEspacos) -> None:
        espacos.salvar(INGLES)
        espacos.salvar(IA)

        espacos.dar_area("redes neurais", INGLES.id)
        espacos.dar_area("redes neurais", IA.id)

        assert espacos.areas() == {"redes neurais": IA.id}

    def test_remover_solta_so_as_areas_dele(self, espacos: RepositorioDeEspacos) -> None:
        espacos.salvar(INGLES)
        espacos.salvar(IA)
        espacos.dar_area("ingles", INGLES.id)
        espacos.dar_area("ia", IA.id)

        espacos.remover(INGLES.id)

        assert INGLES not in espacos.listar()
        assert espacos.areas() == {"ia": IA.id}
