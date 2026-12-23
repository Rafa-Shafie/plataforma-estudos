"""Cursos no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.curriculo.adaptadores.saida.modelos import (
    ConceitoDoModuloRegistro,
    CursoRegistro,
    MaterialRegistro,
    ModuloRegistro,
)
from estudos.curriculo.contratos.curso import CursoId, MaterialId, ModuloId
from estudos.curriculo.dominio.curso import (
    Curso,
    DadosDoCurso,
    DadosDoMaterial,
    Material,
    Modulo,
    OrigemDoCurso,
    TipoDeMaterial,
)

# Número do cadeado do Postgres que protege os cursos (os outros são 001 a 006).
_CADEADO_DOS_CURSOS = 7_242_007


class RepositorioDeCursosPostgres:
    """Cumpre a porta `RepositorioDeCursos`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def travar(self) -> None:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DOS_CURSOS)))

    def obter(self, curso_id: CursoId) -> Curso | None:
        registro = self._sessao.get(CursoRegistro, curso_id)
        return None if registro is None else self._para_dominio(registro)

    def salvar(self, curso: Curso) -> None:
        dados = curso.dados
        self._sessao.merge(
            CursoRegistro(
                id=curso.id,
                nome=dados.nome,
                origem=dados.origem.value,
                codigo=dados.codigo,
                nivel_alvo=None if dados.nivel_alvo is None else dados.nivel_alvo.value,
                so_acompanhar=dados.so_acompanhar,
                criado_em=curso.criado_em,
                removido_em=curso.removido_em,
            )
        )
        self._sessao.flush()  # o curso precisa existir antes dos módulos
        for posicao, modulo in enumerate(curso.modulos):
            self._sessao.merge(
                ModuloRegistro(
                    id=modulo.id,
                    curso_id=curso.id,
                    posicao=posicao,
                    nome=modulo.nome,
                    removido_em=modulo.removido_em,
                )
            )
        self._sessao.flush()  # idem, antes dos materiais
        for modulo in curso.modulos:
            ligacoes = ConceitoDoModuloRegistro.modulo_id == modulo.id
            self._sessao.execute(delete(ConceitoDoModuloRegistro).where(ligacoes))
            self._sessao.add_all(
                ConceitoDoModuloRegistro(modulo_id=modulo.id, conceito_id=conceito_id)
                for conceito_id in modulo.conceitos
            )
            for ordem, material in enumerate(modulo.materiais):
                self._sessao.merge(
                    MaterialRegistro(
                        id=material.id,
                        modulo_id=modulo.id,
                        posicao=ordem,
                        titulo=material.dados.titulo,
                        tipo=material.dados.tipo.value,
                        endereco=material.dados.endereco,
                        removido_em=material.removido_em,
                    )
                )
        self._sessao.flush()

    def listar(self) -> Sequence[Curso]:
        consulta = select(CursoRegistro).order_by(CursoRegistro.criado_em, CursoRegistro.id)
        return [self._para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def _para_dominio(self, registro: CursoRegistro) -> Curso:
        modulos = self._sessao.scalars(
            select(ModuloRegistro)
            .where(ModuloRegistro.curso_id == registro.id)
            .order_by(ModuloRegistro.posicao)
        )
        nivel = registro.nivel_alvo
        return Curso(
            id=CursoId(registro.id),
            dados=DadosDoCurso(
                nome=registro.nome,
                origem=OrigemDoCurso(registro.origem),
                codigo=registro.codigo,
                nivel_alvo=None if nivel is None else NivelDoConceito(nivel),
                so_acompanhar=registro.so_acompanhar,
            ),
            criado_em=registro.criado_em,
            removido_em=registro.removido_em,
            modulos=[
                Modulo(
                    id=ModuloId(m.id),
                    nome=m.nome,
                    removido_em=m.removido_em,
                    materiais=self._materiais(m.id),
                    conceitos=self._conceitos(m.id),
                )
                for m in modulos
            ],
        )

    def _conceitos(self, modulo_id: UUID) -> frozenset[ConceitoId]:
        consulta = select(ConceitoDoModuloRegistro.conceito_id).where(
            ConceitoDoModuloRegistro.modulo_id == modulo_id
        )
        return frozenset(ConceitoId(c) for c in self._sessao.scalars(consulta))

    def _materiais(self, modulo_id: UUID) -> tuple[Material, ...]:
        registros = self._sessao.scalars(
            select(MaterialRegistro)
            .where(MaterialRegistro.modulo_id == modulo_id)
            .order_by(MaterialRegistro.posicao)
        )
        return tuple(
            Material(
                id=MaterialId(r.id),
                dados=DadosDoMaterial(
                    titulo=r.titulo, tipo=TipoDeMaterial(r.tipo), endereco=r.endereco
                ),
                removido_em=r.removido_em,
            )
            for r in registros
        )
