"""Contrato do repositório de cursos: o fake e o Postgres iguais."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from estudos.curriculo.contratos.curso import CursoId, MaterialId, ModuloId
from estudos.curriculo.dominio.curso import (
    Curso,
    DadosDoCurso,
    DadosDoMaterial,
    OrigemDoCurso,
    TipoDeMaterial,
)

BASE = datetime(2026, 12, 2, 15, 0, tzinfo=UTC)


def _curso(numero: int, *, criado_em: datetime = BASE) -> Curso:
    return Curso(
        id=CursoId(UUID(int=numero)),
        dados=DadosDoCurso(nome=f"Curso {numero}", origem=OrigemDoCurso.AUTORAL),
        criado_em=criado_em,
    )


class ContratoDosCursos:
    def test_o_que_nao_existe_volta_vazio(self, cursos: RepositorioDeCursos) -> None:
        assert cursos.obter(CursoId(UUID(int=9))) is None
        assert list(cursos.listar()) == []

    def test_guarda_e_devolve_o_curso_com_os_modulos_em_ordem(
        self, cursos: RepositorioDeCursos
    ) -> None:
        dados = DadosDoCurso(
            nome="Redes",
            origem=OrigemDoCurso.FACULDADE,
            codigo="DGT0284",
            nivel_alvo=NivelDoConceito.AVANCADO,
        )
        curso = Curso(id=CursoId(UUID(int=1)), dados=dados, criado_em=BASE)
        curso.adicionar_modulo(ModuloId(UUID(int=12)), "Camada física")
        curso.adicionar_modulo(ModuloId(UUID(int=11)), "Transporte")
        material = DadosDoMaterial(
            titulo="RFC", tipo=TipoDeMaterial.ARTIGO, endereco="https://exemplo.org/1"
        )
        curso.adicionar_material(curso.modulos[1], MaterialId(UUID(int=22)), material)
        curso.adicionar_material(
            curso.modulos[1],
            MaterialId(UUID(int=21)),
            DadosDoMaterial(titulo="Livro", tipo=TipoDeMaterial.LIVRO),
        )
        curso.ligar_conceitos(curso.modulos[1], frozenset({ConceitoId(UUID(int=31))}))
        cursos.salvar(curso)
        transporte = curso.modulos[1]
        dois = frozenset({ConceitoId(UUID(int=32)), ConceitoId(UUID(int=33))})
        curso.ligar_conceitos(transporte, dois)
        transporte = curso.modulos[1]
        curso.remover_material(transporte, transporte.materiais[0], BASE)
        primeiro = curso.modulos[0]
        curso.remover_modulo(primeiro, BASE + timedelta(days=1))
        curso.remover(BASE + timedelta(days=2))
        cursos.salvar(curso)

        lido = cursos.obter(curso.id)

        assert lido is not None
        assert lido.dados == dados
        assert lido.modulos == curso.modulos
        assert lido.criado_em == BASE
        assert lido.removido_em == BASE + timedelta(days=2)

    def test_lista_do_mais_antigo_ao_mais_novo(self, cursos: RepositorioDeCursos) -> None:
        cursos.salvar(_curso(1, criado_em=BASE + timedelta(days=1)))
        cursos.salvar(_curso(2))

        assert [c.id.int for c in cursos.listar()] == [2, 1]
