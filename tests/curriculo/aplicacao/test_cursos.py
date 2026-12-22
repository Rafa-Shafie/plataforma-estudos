"""Curso e módulo: nada é apagado, e nome repetido é recusado (ADR 0061)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from estudos.conhecimento.contratos.conceito import NivelDoConceito
from estudos.curriculo.aplicacao.cursos import (
    AdicionarModulo,
    CriarCurso,
    EditarCurso,
    ListarCursos,
    RemoverCurso,
    RemoverModulo,
    RenomearModulo,
    RestaurarCurso,
    RestaurarModulo,
)
from estudos.curriculo.aplicacao.erros import (
    CursoNaoEncontrado,
    CursoRepetido,
    ModuloNaoEncontrado,
)
from estudos.curriculo.contratos.curso import CursoId, ModuloId
from estudos.curriculo.dominio.curso import Curso, DadosDoCurso, OrigemDoCurso
from estudos.curriculo.dominio.erros import (
    CursoInvalido,
    CursoRemovido,
    DadoPessoalNoCurso,
    ModuloRepetido,
)
from tests.curriculo.aplicacao.fakes import RepositorioDeCursosEmMemoria
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo


class Mesa:
    def __init__(self) -> None:
        self.cursos = RepositorioDeCursosEmMemoria()
        self.ids = GeradorDeIdsSequencial()
        self.relogio = RelogioFixo(datetime(2026, 12, 2, 12, tzinfo=ZoneInfo("America/Sao_Paulo")))

    def criar(self, nome: str = "Redes") -> CursoId:
        return CriarCurso(cursos=self.cursos, ids=self.ids, relogio=self.relogio).executar(
            DadosDoCurso(nome=nome, origem=OrigemDoCurso.AUTORAL)
        )

    def modulo(self, curso_id: CursoId, nome: str) -> ModuloId:
        return AdicionarModulo(cursos=self.cursos, ids=self.ids).executar(
            curso_id=curso_id, nome=nome
        )

    def curso(self, curso_id: CursoId) -> Curso:
        curso = self.cursos.obter(curso_id)
        assert curso is not None
        return curso


def test_cria_e_lista_por_nome() -> None:
    mesa = Mesa()
    mesa.criar("Redes")
    mesa.criar("arquitetura")

    nomes = [c.dados.nome for c in ListarCursos(cursos=mesa.cursos).executar()]

    assert nomes == ["arquitetura", "Redes"]


def test_nome_repetido_e_recusado_e_o_removido_libera_o_nome() -> None:
    mesa = Mesa()
    primeiro = mesa.criar("Redes")
    with pytest.raises(CursoRepetido):
        mesa.criar("  redes ")

    RemoverCurso(cursos=mesa.cursos, relogio=mesa.relogio).executar(curso_id=primeiro)
    mesa.criar("Redes")

    with pytest.raises(CursoRepetido):
        RestaurarCurso(cursos=mesa.cursos).executar(curso_id=primeiro)


def test_curso_removido_nao_muda_ate_voltar() -> None:
    mesa = Mesa()
    curso_id = mesa.criar()
    RemoverCurso(cursos=mesa.cursos, relogio=mesa.relogio).executar(curso_id=curso_id)

    with pytest.raises(CursoRemovido):
        mesa.modulo(curso_id, "Transporte")

    RestaurarCurso(cursos=mesa.cursos).executar(curso_id=curso_id)
    mesa.modulo(curso_id, "Transporte")


def test_modulos_ficam_na_ordem_e_saem_com_volta() -> None:
    mesa = Mesa()
    curso_id = mesa.criar()
    fisica = mesa.modulo(curso_id, "Física")
    mesa.modulo(curso_id, "Transporte")

    RenomearModulo(cursos=mesa.cursos).executar(
        curso_id=curso_id, modulo_id=fisica, nome="Camada física"
    )
    RemoverModulo(cursos=mesa.cursos, relogio=mesa.relogio).executar(
        curso_id=curso_id, modulo_id=fisica
    )
    assert [(m.nome, m.removido) for m in mesa.curso(curso_id).modulos] == [
        ("Camada física", True),
        ("Transporte", False),
    ]

    RestaurarModulo(cursos=mesa.cursos).executar(curso_id=curso_id, modulo_id=fisica)
    assert not mesa.curso(curso_id).modulos[0].removido


def test_modulo_repetido_ou_inexistente() -> None:
    mesa = Mesa()
    curso_id = mesa.criar()
    mesa.modulo(curso_id, "Transporte")

    with pytest.raises(ModuloRepetido):
        mesa.modulo(curso_id, "TRANSPORTE")
    with pytest.raises(ModuloNaoEncontrado):
        RenomearModulo(cursos=mesa.cursos).executar(
            curso_id=curso_id, modulo_id=ModuloId(UUID(int=999)), nome="x"
        )
    with pytest.raises(CursoNaoEncontrado):
        mesa.modulo(CursoId(UUID(int=999)), "x")


def test_so_acompanhar_nao_leva_nivel_alvo() -> None:
    mesa = Mesa()
    curso_id = mesa.criar()

    EditarCurso(cursos=mesa.cursos).executar(
        curso_id=curso_id,
        dados=DadosDoCurso(
            nome="Web",
            origem=OrigemDoCurso.FACULDADE,
            nivel_alvo=NivelDoConceito.BASICO,
            so_acompanhar=True,
        ),
    )

    assert mesa.curso(curso_id).dados.nivel_alvo is None


@pytest.mark.parametrize(
    ("nome", "erro"),
    [("  ", CursoInvalido), ("x" * 121, CursoInvalido), ("a@b.com", DadoPessoalNoCurso)],
)
def test_nome_invalido(nome: str, erro: type[Exception]) -> None:
    with pytest.raises(erro):
        DadosDoCurso(nome=nome, origem=OrigemDoCurso.EXTERNO)
