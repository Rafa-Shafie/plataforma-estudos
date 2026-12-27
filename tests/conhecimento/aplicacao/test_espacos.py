"""Espaços: conjuntos de áreas estudados à parte (ADR 0064)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.aplicacao.erros import (
    AreaSemConceito,
    EspacoNaoEncontrado,
    EspacoNaoPodeSair,
    NomeDeEspacoRepetido,
    OrdemDeEspacosInvalida,
)
from estudos.conhecimento.aplicacao.espacos import (
    ConsultaDeEspacosPeloRepositorio,
    CriarEspaco,
    ListarEspacos,
    MoverArea,
    OrdenarEspacos,
    RenomearEspaco,
    TirarEspaco,
)
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.erros import NomeDeEspacoInvalido
from tests.conhecimento.aplicacao.fakes import (
    RepositorioDeConceitosEmMemoria,
    RepositorioDeEspacosEmMemoria,
)
from tests.fakes.comum import GeradorDeIdsSequencial


class Mesa:
    def __init__(self) -> None:
        self.espacos = RepositorioDeEspacosEmMemoria()
        self.conceitos = RepositorioDeConceitosEmMemoria()
        self.ids = GeradorDeIdsSequencial()
        self.padrao = self.espacos.listar()[0].id

    def conceito(self, nome: str, area: str | None, *, descartado: bool = False) -> None:
        conceito = Conceito.propor(id=ConceitoId(self.ids.novo()), nome=nome, area=area)
        if descartado:
            conceito.descartar()
        self.conceitos.salvar(conceito)

    def criar(self, nome: str) -> EspacoId:
        return CriarEspaco(espacos=self.espacos, ids=self.ids).executar(nome=nome)

    def mover(self, area: str, espaco_id: EspacoId) -> None:
        MoverArea(espacos=self.espacos, conceitos=self.conceitos).executar(
            area=area, espaco_id=espaco_id
        )

    def tirar(self, espaco_id: EspacoId) -> None:
        TirarEspaco(espacos=self.espacos, conceitos=self.conceitos).executar(espaco_id=espaco_id)

    def espaco_de(self, area: str | None) -> EspacoId:
        return ConsultaDeEspacosPeloRepositorio(espacos=self.espacos).das_areas([area])[area]

    def tela(self) -> list[tuple[str, dict[str, int]]]:
        listados = ListarEspacos(espacos=self.espacos, conceitos=self.conceitos).executar()
        return [(e.nome, {a.area: a.conceitos for a in e.areas}) for e in listados]


def test_sem_criar_nada_tudo_e_do_padrao() -> None:
    mesa = Mesa()
    mesa.conceito("TCP", "Redes")
    mesa.conceito("UDP", "Redes")
    mesa.conceito("solto", None)

    assert mesa.tela() == [("Tecnologia", {"Redes": 2})]
    assert mesa.espaco_de("Redes") == mesa.espaco_de(None) == mesa.padrao


def test_criar_ja_reserva_a_area_de_mesmo_nome_mesmo_antes_de_ela_existir() -> None:
    mesa = Mesa()

    ingles = mesa.criar("  Inglês ")
    mesa.conceito("Conectivos", "ingles")
    mesa.conceito("Verbos", " INGLÊS")

    assert mesa.espaco_de("Inglês") == ingles
    assert mesa.tela() == [("Tecnologia", {}), ("Inglês", {"INGLÊS": 1, "ingles": 1})]


def test_mover_uma_area_divide_um_espaco_em_dois_e_da_para_voltar() -> None:
    mesa = Mesa()
    mesa.conceito("Atenção", "Modelos de linguagem")
    mesa.conceito("TCP", "Redes")
    ia = mesa.criar("IA")

    mesa.mover("Modelos de linguagem", ia)
    assert mesa.tela() == [("Tecnologia", {"Redes": 1}), ("IA", {"Modelos de linguagem": 1})]

    mesa.mover("Modelos de linguagem", mesa.padrao)
    assert mesa.tela()[1] == ("IA", {})


def test_so_move_area_com_conceito_e_para_espaco_que_existe() -> None:
    mesa = Mesa()
    mesa.conceito("TCP", "Redes")

    with pytest.raises(AreaSemConceito):
        mesa.mover("Culinária", mesa.padrao)
    with pytest.raises(EspacoNaoEncontrado):
        mesa.mover("Redes", EspacoId(UUID(int=999)))


def test_renomear_nao_mexe_nas_areas() -> None:
    mesa = Mesa()
    ingles = mesa.criar("Inglês")

    RenomearEspaco(espacos=mesa.espacos).executar(espaco_id=ingles, nome="English")

    assert mesa.espaco_de("Inglês") == ingles
    assert mesa.espaco_de("English") == mesa.padrao


def test_o_nome_nao_se_repete_nem_fica_vazio_ou_longo_demais() -> None:
    mesa = Mesa()
    ingles = mesa.criar("Inglês")

    with pytest.raises(NomeDeEspacoRepetido):
        mesa.criar("ingles")
    with pytest.raises(NomeDeEspacoRepetido):
        RenomearEspaco(espacos=mesa.espacos).executar(espaco_id=ingles, nome="tecnologia")
    RenomearEspaco(espacos=mesa.espacos).executar(espaco_id=ingles, nome="INGLÊS")
    for nome in ("   ", "a" * 41):
        with pytest.raises(NomeDeEspacoInvalido):
            mesa.criar(nome)


def test_so_sai_espaco_vazio_e_nunca_o_padrao() -> None:
    mesa = Mesa()
    ingles = mesa.criar("Inglês")
    mesa.conceito("Conectivos", "Inglês")

    with pytest.raises(EspacoNaoPodeSair):
        mesa.tirar(ingles)
    with pytest.raises(EspacoNaoPodeSair):
        mesa.tirar(mesa.padrao)

    mesa.mover("Inglês", mesa.padrao)
    mesa.tirar(ingles)
    assert mesa.tela() == [("Tecnologia", {"Inglês": 1})]


def test_conceito_descartado_nao_segura_o_espaco() -> None:
    mesa = Mesa()
    ingles = mesa.criar("Inglês")
    mesa.conceito("Conectivos", "Inglês", descartado=True)

    mesa.tirar(ingles)

    assert mesa.tela() == [("Tecnologia", {})]


def test_a_ordem_e_a_que_ele_escolher_com_todos_os_espacos() -> None:
    mesa = Mesa()
    ingles, ia = mesa.criar("Inglês"), mesa.criar("IA")
    ordenar = OrdenarEspacos(espacos=mesa.espacos)

    ordenar.executar(espaco_ids=[ia, mesa.padrao, ingles])

    assert [nome for nome, _ in mesa.tela()] == ["IA", "Tecnologia", "Inglês"]
    for errada in ([ia, ingles], [ia, ia, ingles], [ia, ingles, EspacoId(UUID(int=999))]):
        with pytest.raises(OrdemDeEspacosInvalida):
            ordenar.executar(espaco_ids=errada)
