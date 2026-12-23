"""Casos de uso de curso e módulo (ADR 0061). Nada aqui cria conceito nem card."""

from __future__ import annotations

from collections.abc import Collection

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    SituacaoDeAprovacao,
)
from estudos.curriculo.aplicacao.erros import (
    ConceitoIndisponivel,
    CursoNaoEncontrado,
    CursoRepetido,
    MaterialNaoEncontrado,
    ModuloNaoEncontrado,
)
from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from estudos.curriculo.contratos.curso import CursoId, MaterialId, ModuloId
from estudos.curriculo.dominio.curso import Curso, DadosDoCurso, DadosDoMaterial, Material, Modulo


class ListarCursos:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(self) -> list[Curso]:
        """Por nome, inclusive os removidos: quem mostra separa."""
        return sorted(self._cursos.listar(), key=lambda c: (c.dados.nome.casefold(), c.id))


class CriarCurso:
    def __init__(self, *, cursos: RepositorioDeCursos, ids: GeradorDeIds, relogio: Relogio) -> None:
        self._cursos = cursos
        self._ids = ids
        self._relogio = relogio

    def executar(self, dados: DadosDoCurso) -> CursoId:
        self._cursos.travar()
        curso = Curso(id=CursoId(self._ids.novo()), dados=dados, criado_em=self._relogio.agora())
        _exigir_nome_livre(self._cursos, dados.nome, curso.id)
        self._cursos.salvar(curso)
        return curso.id


class EditarCurso:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(self, *, curso_id: CursoId, dados: DadosDoCurso) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        _exigir_nome_livre(self._cursos, dados.nome, curso_id)
        curso.editar(dados)
        self._cursos.salvar(curso)


class RemoverCurso:
    def __init__(self, *, cursos: RepositorioDeCursos, relogio: Relogio) -> None:
        self._cursos = cursos
        self._relogio = relogio

    def executar(self, *, curso_id: CursoId) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        curso.remover(self._relogio.agora())
        self._cursos.salvar(curso)


class RestaurarCurso:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(self, *, curso_id: CursoId) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        _exigir_nome_livre(self._cursos, curso.dados.nome, curso_id)
        curso.restaurar()
        self._cursos.salvar(curso)


class AdicionarModulo:
    def __init__(self, *, cursos: RepositorioDeCursos, ids: GeradorDeIds) -> None:
        self._cursos = cursos
        self._ids = ids

    def executar(self, *, curso_id: CursoId, nome: str) -> ModuloId:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        modulo_id = ModuloId(self._ids.novo())
        curso.adicionar_modulo(modulo_id, nome)
        self._cursos.salvar(curso)
        return modulo_id


class RenomearModulo:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(self, *, curso_id: CursoId, modulo_id: ModuloId, nome: str) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        curso.renomear_modulo(_modulo(curso, modulo_id), nome)
        self._cursos.salvar(curso)


class RemoverModulo:
    def __init__(self, *, cursos: RepositorioDeCursos, relogio: Relogio) -> None:
        self._cursos = cursos
        self._relogio = relogio

    def executar(self, *, curso_id: CursoId, modulo_id: ModuloId) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        curso.remover_modulo(_modulo(curso, modulo_id), self._relogio.agora())
        self._cursos.salvar(curso)


class RestaurarModulo:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(self, *, curso_id: CursoId, modulo_id: ModuloId) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        curso.restaurar_modulo(_modulo(curso, modulo_id))
        self._cursos.salvar(curso)


class AdicionarMaterial:
    def __init__(self, *, cursos: RepositorioDeCursos, ids: GeradorDeIds) -> None:
        self._cursos = cursos
        self._ids = ids

    def executar(
        self, *, curso_id: CursoId, modulo_id: ModuloId, dados: DadosDoMaterial
    ) -> MaterialId:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        material_id = MaterialId(self._ids.novo())
        curso.adicionar_material(_modulo(curso, modulo_id), material_id, dados)
        self._cursos.salvar(curso)
        return material_id


class EditarMaterial:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(
        self,
        *,
        curso_id: CursoId,
        modulo_id: ModuloId,
        material_id: MaterialId,
        dados: DadosDoMaterial,
    ) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        modulo = _modulo(curso, modulo_id)
        curso.editar_material(modulo, _material(modulo, material_id), dados)
        self._cursos.salvar(curso)


class RemoverMaterial:
    def __init__(self, *, cursos: RepositorioDeCursos, relogio: Relogio) -> None:
        self._cursos = cursos
        self._relogio = relogio

    def executar(self, *, curso_id: CursoId, modulo_id: ModuloId, material_id: MaterialId) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        modulo = _modulo(curso, modulo_id)
        curso.remover_material(modulo, _material(modulo, material_id), self._relogio.agora())
        self._cursos.salvar(curso)


class RestaurarMaterial:
    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def executar(self, *, curso_id: CursoId, modulo_id: ModuloId, material_id: MaterialId) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        modulo = _modulo(curso, modulo_id)
        curso.restaurar_material(modulo, _material(modulo, material_id))
        self._cursos.salvar(curso)


class LigarConceitos:
    def __init__(self, *, cursos: RepositorioDeCursos, conceitos: ConsultaDeConceitos) -> None:
        self._cursos = cursos
        self._conceitos = conceitos

    def executar(
        self, *, curso_id: CursoId, modulo_id: ModuloId, conceito_ids: Collection[ConceitoId]
    ) -> None:
        self._cursos.travar()
        curso = _obter(self._cursos, curso_id)
        modulo = _modulo(curso, modulo_id)
        pedidos = frozenset(conceito_ids)
        # Só o que entra agora é conferido: um descartado depois de ligado não trava o módulo.
        for conceito_id in pedidos - modulo.conceitos:
            situacao = self._conceitos.situacao_do(conceito_id)
            if situacao is None or situacao is SituacaoDeAprovacao.DESCARTADO:
                raise ConceitoIndisponivel
        curso.ligar_conceitos(modulo, pedidos)
        self._cursos.salvar(curso)


def _material(modulo: Modulo, material_id: MaterialId) -> Material:
    material = modulo.material(material_id)
    if material is None:
        raise MaterialNaoEncontrado
    return material


def _obter(cursos: RepositorioDeCursos, curso_id: CursoId) -> Curso:
    curso = cursos.obter(curso_id)
    if curso is None:
        raise CursoNaoEncontrado
    return curso


def _modulo(curso: Curso, modulo_id: ModuloId) -> Modulo:
    modulo = curso.modulo(modulo_id)
    if modulo is None:
        raise ModuloNaoEncontrado
    return modulo


def _exigir_nome_livre(cursos: RepositorioDeCursos, nome: str, menos: CursoId) -> None:
    if any(c.tem_o_mesmo_nome(nome) for c in cursos.listar() if not c.removido and c.id != menos):
        raise CursoRepetido
