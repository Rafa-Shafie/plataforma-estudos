"""O assistente monta a estrutura de um curso, e ela entra direto (ADR 0061).

Ele só acrescenta: não muda nem apaga o que existe, e o que o Rafael removeu não volta.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.compartilhado.texto import chave
from estudos.curriculo.aplicacao.erros import CursoGrandeDemais
from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from estudos.curriculo.contratos.curso import CursoId, MaterialId, ModuloId
from estudos.curriculo.dominio.curso import Curso, DadosDoCurso, DadosDoMaterial, Modulo

MAXIMO_DE_MODULOS_POR_PEDIDO = 30
MAXIMO_DE_MATERIAIS_POR_MODULO = 20


@dataclass(frozen=True)
class PedidoDeModulo:
    nome: str
    materiais: Sequence[DadosDoMaterial] = ()


class DesfechoDoCurso(StrEnum):
    CRIADO = "criado"
    ACRESCENTADO = "acrescentado"
    SEM_NOVIDADE = "sem_novidade"
    REMOVIDO = "removido"
    """O Rafael removeu este curso: nada foi registrado."""


@dataclass(frozen=True)
class RegistroDeCurso:
    desfecho: DesfechoDoCurso
    curso: Curso
    modulos_criados: tuple[str, ...] = ()
    materiais_criados: tuple[str, ...] = ()
    ficaram_removidos: tuple[str, ...] = ()
    """Módulos e materiais pedidos que ele já tinha removido."""


class RegistrarCurso:
    def __init__(self, *, cursos: RepositorioDeCursos, ids: GeradorDeIds, relogio: Relogio) -> None:
        self._cursos = cursos
        self._ids = ids
        self._relogio = relogio

    def executar(
        self, dados: DadosDoCurso, modulos: Sequence[PedidoDeModulo] = ()
    ) -> RegistroDeCurso:
        if len(modulos) > MAXIMO_DE_MODULOS_POR_PEDIDO or any(
            len(m.materiais) > MAXIMO_DE_MATERIAIS_POR_MODULO for m in modulos
        ):
            raise CursoGrandeDemais(MAXIMO_DE_MODULOS_POR_PEDIDO, MAXIMO_DE_MATERIAIS_POR_MODULO)
        self._cursos.travar()
        mesmos = [c for c in self._cursos.listar() if c.tem_o_mesmo_nome(dados.nome)]
        curso = next((c for c in mesmos if not c.removido), None)
        if curso is None and mesmos:
            return RegistroDeCurso(desfecho=DesfechoDoCurso.REMOVIDO, curso=mesmos[-1])
        novo = curso is None
        if curso is None:
            curso = Curso(
                id=CursoId(self._ids.novo()), dados=dados, criado_em=self._relogio.agora()
            )

        modulos_criados: list[str] = []
        materiais_criados: list[str] = []
        removidos: list[str] = []
        for pedido in modulos:
            modulo = _achar(curso, pedido.nome)
            if modulo is None:
                modulo_id = ModuloId(self._ids.novo())
                curso.adicionar_modulo(modulo_id, pedido.nome)
                modulo = curso.modulo(modulo_id)
                assert modulo is not None  # acabou de entrar
                modulos_criados.append(modulo.nome)
            elif modulo.removido:
                removidos.append(modulo.nome)
                continue
            for material in pedido.materiais:
                atual = curso.modulo(modulo.id)
                assert atual is not None
                igual = [m for m in atual.materiais if m.dados.e_o_mesmo_que(material)]
                if not igual:
                    curso.adicionar_material(atual, MaterialId(self._ids.novo()), material)
                    materiais_criados.append(material.titulo)
                elif all(m.removido for m in igual):
                    removidos.append(material.titulo)

        if novo:
            desfecho = DesfechoDoCurso.CRIADO
        elif modulos_criados or materiais_criados:
            desfecho = DesfechoDoCurso.ACRESCENTADO
        else:
            desfecho = DesfechoDoCurso.SEM_NOVIDADE
        if desfecho is not DesfechoDoCurso.SEM_NOVIDADE:
            self._cursos.salvar(curso)
        return RegistroDeCurso(
            desfecho=desfecho,
            curso=curso,
            modulos_criados=tuple(modulos_criados),
            materiais_criados=tuple(materiais_criados),
            ficaram_removidos=tuple(removidos),
        )


def _achar(curso: Curso, nome: str) -> Modulo | None:
    """O módulo presente com esse nome; se não houver, o removido."""
    mesmos = [m for m in curso.modulos if chave(m.nome) == chave(nome)]
    return next((m for m in mesmos if not m.removido), mesmos[-1] if mesmos else None)
