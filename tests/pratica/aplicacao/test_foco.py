"""O foco: a meta do dia só usa cards novos das áreas escolhidas (ADR 0059)."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

import pytest

from estudos.curriculo.contratos.curso import CursoId
from estudos.pratica.aplicacao.consultar_revisoes import ConsultarRevisoes
from estudos.pratica.aplicacao.erros import AreaInexistente, CursoSemFoco
from estudos.pratica.aplicacao.foco import (
    ConsultarFoco,
    PorAreaEmFoco,
    PorCursoEmFoco,
    TirarAreaDoFoco,
    TirarCursoDoFoco,
)
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from tests.pratica.aplicacao.cenario import Cenario


def _focar(cenario: Cenario, area: str) -> None:
    PorAreaEmFoco(foco=cenario.foco, conceitos=cenario.conceitos).executar(area=area)


def _duas_areas(cenario: Cenario) -> tuple[list[CardId], list[CardId]]:
    """Dois cards de Redes, mais antigos, e dois de Dados."""
    redes = cenario.conceito(nome="TCP", area="Redes")
    dados = cenario.conceito(nome="Índice", area="Dados")
    return (
        [cenario.card_ativo(redes, f"rede {i}") for i in range(2)],
        [cenario.card_ativo(dados, f"dado {i}") for i in range(2)],
    )


def _novos(cenario: Cenario, *, continuar: bool = False) -> list[CardId]:
    sessao = cenario.iniciar_sessao().executar(continuar=continuar)
    return [card.card_id for card in sessao.novos]


def test_com_foco_so_vem_card_novo_dele_e_a_meta_nao_se_completa() -> None:
    cenario = Cenario(meta_de_novos=3)
    _, dados = _duas_areas(cenario)

    _focar(cenario, "Dados")
    sessao = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in sessao.novos] == dados
    assert sessao.ha_mais_novos


def test_o_foco_respeita_a_meta() -> None:
    cenario = Cenario(meta_de_novos=1)
    _, dados = _duas_areas(cenario)
    _focar(cenario, "Dados")

    assert _novos(cenario) == dados[:1]


def test_continuar_traz_primeiro_os_do_foco_e_depois_os_de_fora_um_por_vez() -> None:
    cenario = Cenario(meta_de_novos=1)
    redes, dados = _duas_areas(cenario)
    _focar(cenario, "Dados")

    vistos = []
    for _ in range(4):
        [proximo] = _novos(cenario, continuar=True)
        vistos.append(proximo)
        cenario.responder_card().executar(card_id=proximo, nota=Nota.BOM)

    assert vistos == dados + redes
    assert _novos(cenario, continuar=True) == []


def test_acabou_o_foco_antes_da_meta_continuar_traz_um_de_fora() -> None:
    cenario = Cenario(meta_de_novos=10)
    redes, dados = _duas_areas(cenario)
    _focar(cenario, "Dados")
    for card_id in dados:
        cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    assert _novos(cenario) == []
    assert cenario.iniciar_sessao().executar().ha_mais_novos
    assert _novos(cenario, continuar=True) == redes[:1]


def test_os_vencidos_vem_de_qualquer_area() -> None:
    cenario = Cenario()
    redes, _ = _duas_areas(cenario)
    cenario.responder_card().executar(card_id=redes[0], nota=Nota.DIFICIL)
    _focar(cenario, "Dados")
    cenario.relogio.avancar(timedelta(days=1))

    sessao = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in sessao.vencidos] == redes[:1]


def test_tirar_a_ultima_area_volta_ao_normal() -> None:
    cenario = Cenario()
    redes, dados = _duas_areas(cenario)
    _focar(cenario, "Dados")

    TirarAreaDoFoco(foco=cenario.foco).executar(area="Dados")

    assert _novos(cenario) == redes + dados


def test_o_foco_vem_por_nome_e_so_aceita_area_que_existe() -> None:
    cenario = Cenario()
    _duas_areas(cenario)
    _focar(cenario, "Redes")
    _focar(cenario, "Dados")

    marcado = ConsultarFoco(foco=cenario.foco, cursos=cenario.cursos).executar()
    assert marcado.areas == ("Dados", "Redes")
    with pytest.raises(AreaInexistente):
        _focar(cenario, "Culinária")


def test_a_consulta_conta_os_novos_de_hoje_pela_mesma_regra() -> None:
    cenario = Cenario()
    _duas_areas(cenario)
    _focar(cenario, "Dados")

    panorama = ConsultarRevisoes(
        cards=cenario.cards,
        revisoes=cenario.revisoes,
        conceitos=cenario.conceitos,
        foco=cenario.foco,
        cursos=cenario.cursos,
        relogio=cenario.relogio,
        parametros=cenario.parametros,
    ).executar()

    assert panorama.novos_disponiveis_hoje == 2
    assert panorama.novos_na_fila == 4


CURSO = CursoId(UUID(int=900))


def test_curso_em_foco_traz_os_novos_dos_conceitos_ligados_somado_as_areas() -> None:
    cenario = Cenario(meta_de_novos=10)
    _, dados = _duas_areas(cenario)
    web = cenario.conceito(nome="HTTP", area="Web")
    do_curso = cenario.card_ativo(web, "http")
    cenario.cursos.definir(CURSO, web)

    PorCursoEmFoco(foco=cenario.foco, cursos=cenario.cursos).executar(curso_id=CURSO)
    assert _novos(cenario) == [do_curso]

    _focar(cenario, "Dados")
    assert _novos(cenario) == [*dados, do_curso]

    TirarCursoDoFoco(foco=cenario.foco).executar(curso_id=CURSO)
    assert _novos(cenario) == dados


def test_curso_sem_conceito_nao_traz_novo_e_o_que_sumiu_nao_conta() -> None:
    cenario = Cenario()
    redes, dados = _duas_areas(cenario)
    cenario.cursos.definir(CURSO)
    PorCursoEmFoco(foco=cenario.foco, cursos=cenario.cursos).executar(curso_id=CURSO)

    assert _novos(cenario) == []

    del cenario.cursos.cursos[CURSO]  # removido no Currículo
    assert _novos(cenario) == redes + dados
    assert ConsultarFoco(foco=cenario.foco, cursos=cenario.cursos).executar().cursos == ()


def test_so_entra_em_foco_curso_que_pode() -> None:
    cenario = Cenario()

    with pytest.raises(CursoSemFoco):
        PorCursoEmFoco(foco=cenario.foco, cursos=cenario.cursos).executar(curso_id=CURSO)
