"""Materiais e o registro pelo assistente, que só acrescenta (ADR 0061)."""

from __future__ import annotations

import pytest

from estudos.curriculo.aplicacao.cursos import (
    AdicionarMaterial,
    EditarMaterial,
    RemoverCurso,
    RemoverMaterial,
    RemoverModulo,
    RestaurarMaterial,
)
from estudos.curriculo.aplicacao.erros import CursoGrandeDemais
from estudos.curriculo.aplicacao.registrar_curso import (
    DesfechoDoCurso,
    PedidoDeModulo,
    RegistrarCurso,
    RegistroDeCurso,
)
from estudos.curriculo.dominio.curso import (
    DadosDoCurso,
    DadosDoMaterial,
    OrigemDoCurso,
    TipoDeMaterial,
)
from estudos.curriculo.dominio.erros import (
    DadoPessoalNoCurso,
    EnderecoInvalido,
    MaterialRepetido,
    ModuloRemovido,
)
from tests.curriculo.aplicacao.test_cursos import Mesa

RFC = DadosDoMaterial(
    titulo="RFC 9110", tipo=TipoDeMaterial.ARTIGO, endereco="https://exemplo.org/rfc9110"
)
REDES = DadosDoCurso(nome="Redes", origem=OrigemDoCurso.AUTORAL)


def _registrar(mesa: Mesa, *modulos: PedidoDeModulo) -> RegistroDeCurso:
    caso = RegistrarCurso(cursos=mesa.cursos, ids=mesa.ids, relogio=mesa.relogio)
    return caso.executar(REDES, modulos)


def test_edita_remove_e_restaura_um_material() -> None:
    mesa = Mesa()
    curso_id = mesa.criar()
    modulo_id = mesa.modulo(curso_id, "HTTP")
    material_id = AdicionarMaterial(cursos=mesa.cursos, ids=mesa.ids).executar(
        curso_id=curso_id, modulo_id=modulo_id, dados=RFC
    )

    outro = DadosDoMaterial(titulo="Semântica do HTTP", tipo=TipoDeMaterial.PAPER)
    EditarMaterial(cursos=mesa.cursos).executar(
        curso_id=curso_id, modulo_id=modulo_id, material_id=material_id, dados=outro
    )
    RemoverMaterial(cursos=mesa.cursos, relogio=mesa.relogio).executar(
        curso_id=curso_id, modulo_id=modulo_id, material_id=material_id
    )
    [material] = mesa.curso(curso_id).modulos[0].materiais
    assert material.dados == outro
    assert material.removido

    RestaurarMaterial(cursos=mesa.cursos).executar(
        curso_id=curso_id, modulo_id=modulo_id, material_id=material_id
    )
    assert not mesa.curso(curso_id).modulos[0].materiais[0].removido
    with pytest.raises(MaterialRepetido):
        AdicionarMaterial(cursos=mesa.cursos, ids=mesa.ids).executar(
            curso_id=curso_id, modulo_id=modulo_id, dados=outro
        )


def test_modulo_removido_nao_recebe_material() -> None:
    mesa = Mesa()
    curso_id = mesa.criar()
    modulo_id = mesa.modulo(curso_id, "HTTP")
    RemoverModulo(cursos=mesa.cursos, relogio=mesa.relogio).executar(
        curso_id=curso_id, modulo_id=modulo_id
    )

    with pytest.raises(ModuloRemovido):
        AdicionarMaterial(cursos=mesa.cursos, ids=mesa.ids).executar(
            curso_id=curso_id, modulo_id=modulo_id, dados=RFC
        )


@pytest.mark.parametrize(
    ("endereco", "erro"),
    [
        ("javascript:alert(1)", EnderecoInvalido),
        ("exemplo.org/sem-protocolo", EnderecoInvalido),
        ("https://usuario:senha@exemplo.org", EnderecoInvalido),
        ("https://exemplo.org/?quem=a%40b.com", DadoPessoalNoCurso),
    ],
)
def test_endereco_recusado(endereco: str, erro: type[Exception]) -> None:
    with pytest.raises(erro):
        DadosDoMaterial(titulo="x", tipo=TipoDeMaterial.OUTRO, endereco=endereco)


def test_endereco_com_numero_longo_e_aceito() -> None:
    endereco = "https://exemplo.org/abs/1234567890"

    dados = DadosDoMaterial(titulo="x", tipo=TipoDeMaterial.PAPER, endereco=endereco)

    assert dados.endereco == endereco


def test_registrar_de_novo_so_acrescenta() -> None:
    mesa = Mesa()
    primeiro = _registrar(mesa, PedidoDeModulo("HTTP", [RFC]))
    igual = _registrar(mesa, PedidoDeModulo("http", [RFC]))
    mais = _registrar(mesa, PedidoDeModulo("TCP"))

    assert (primeiro.desfecho, igual.desfecho, mais.desfecho) == (
        DesfechoDoCurso.CRIADO,
        DesfechoDoCurso.SEM_NOVIDADE,
        DesfechoDoCurso.ACRESCENTADO,
    )
    curso = mesa.curso(primeiro.curso.id)
    assert [(m.nome, len(m.materiais)) for m in curso.modulos] == [("HTTP", 1), ("TCP", 0)]


def test_o_que_ele_removeu_nao_volta_pelo_assistente() -> None:
    mesa = Mesa()
    curso = _registrar(mesa, PedidoDeModulo("HTTP", [RFC]), PedidoDeModulo("TCP")).curso
    http, tcp = mesa.curso(curso.id).modulos
    RemoverMaterial(cursos=mesa.cursos, relogio=mesa.relogio).executar(
        curso_id=curso.id, modulo_id=http.id, material_id=http.materiais[0].id
    )
    RemoverModulo(cursos=mesa.cursos, relogio=mesa.relogio).executar(
        curso_id=curso.id, modulo_id=tcp.id
    )

    de_novo = _registrar(mesa, PedidoDeModulo("HTTP", [RFC]), PedidoDeModulo("TCP"))

    assert de_novo.desfecho is DesfechoDoCurso.SEM_NOVIDADE
    assert de_novo.ficaram_removidos == ("RFC 9110", "TCP")

    RemoverCurso(cursos=mesa.cursos, relogio=mesa.relogio).executar(curso_id=curso.id)
    assert _registrar(mesa).desfecho is DesfechoDoCurso.REMOVIDO
    assert len(mesa.cursos.listar()) == 1


def test_pedido_grande_demais_e_recusado() -> None:
    with pytest.raises(CursoGrandeDemais):
        _registrar(Mesa(), *[PedidoDeModulo(f"m{i}") for i in range(31)])
