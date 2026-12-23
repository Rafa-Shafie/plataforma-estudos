"""Agregado Curso, com os módulos dele em ordem (ADR 0061)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from urllib.parse import unquote, urlsplit

from estudos.compartilhado.instante import exigir_fuso
from estudos.compartilhado.texto import chave, tem_dado_pessoal, tem_email
from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.curriculo.contratos.curso import CursoId, MaterialId, ModuloId
from estudos.curriculo.dominio.erros import (
    CursoInvalido,
    CursoRemovido,
    CursoSoAcompanha,
    DadoPessoalNoCurso,
    EnderecoInvalido,
    MaterialRepetido,
    ModuloRemovido,
    ModuloRepetido,
)

TAMANHO_DO_NOME = 120
TAMANHO_DO_CODIGO = 20
TAMANHO_DO_MODULO = 160
TAMANHO_DO_TITULO = 200
TAMANHO_DO_ENDERECO = 500


class OrigemDoCurso(StrEnum):
    FACULDADE = "faculdade"
    AUTORAL = "autoral"
    """O que o Rafael estuda por conta própria."""
    EXTERNO = "externo"


class TipoDeMaterial(StrEnum):
    ARTIGO = "artigo"
    PAPER = "paper"
    VIDEO = "video"
    LIVRO = "livro"
    CURSO = "curso"
    OUTRO = "outro"


@dataclass(frozen=True)
class DadosDoMaterial:
    """A referência a um material, já conferida. O texto do material nunca é guardado."""

    titulo: str
    tipo: TipoDeMaterial
    endereco: str | None = None

    def __post_init__(self) -> None:
        titulo = _texto(self.titulo, "O título do material", TAMANHO_DO_TITULO)
        object.__setattr__(self, "titulo", titulo)
        object.__setattr__(self, "endereco", _endereco(self.endereco))

    def e_o_mesmo_que(self, outro: DadosDoMaterial) -> bool:
        """Mesmo título ou mesmo endereço."""
        return chave(self.titulo) == chave(outro.titulo) or (
            self.endereco is not None and self.endereco == outro.endereco
        )


@dataclass(frozen=True)
class Material:
    id: MaterialId
    dados: DadosDoMaterial
    removido_em: datetime | None = None

    @property
    def removido(self) -> bool:
        return self.removido_em is not None


@dataclass(frozen=True)
class Modulo:
    id: ModuloId
    nome: str
    removido_em: datetime | None = None
    materiais: tuple[Material, ...] = ()
    """Na ordem em que entraram, inclusive os removidos."""
    conceitos: frozenset[ConceitoId] = frozenset()
    """Os conceitos ligados (ADR 0061). Ligar não cria conceito nem card."""

    @property
    def removido(self) -> bool:
        return self.removido_em is not None

    def material(self, material_id: MaterialId) -> Material | None:
        return next((m for m in self.materiais if m.id == material_id), None)


@dataclass(frozen=True)
class DadosDoCurso:
    """O que o Rafael escreve sobre um curso, já conferido.

    "Só acompanhar" é um modo sem conceitos nem cards, então não leva nível-alvo.
    """

    nome: str
    origem: OrigemDoCurso
    codigo: str | None = None
    nivel_alvo: NivelDoConceito | None = None
    so_acompanhar: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "nome", _texto(self.nome, "O nome do curso", TAMANHO_DO_NOME))
        codigo = (self.codigo or "").strip()
        object.__setattr__(
            self, "codigo", _texto(codigo, "O código", TAMANHO_DO_CODIGO) if codigo else None
        )
        if self.so_acompanhar:
            object.__setattr__(self, "nivel_alvo", None)


def _texto(valor: str, o_que: str, tamanho: int) -> str:
    limpo = " ".join(valor.split())
    if not limpo or len(limpo) > tamanho:
        raise CursoInvalido(f"{o_que} precisa ter de 1 a {tamanho} caracteres.")
    if tem_dado_pessoal(limpo):
        raise DadoPessoalNoCurso
    return limpo


def _endereco(valor: str | None) -> str | None:
    """Só http e https: a PWA mostra o endereço como link."""
    limpo = (valor or "").strip()
    if not limpo:
        return None
    try:
        partes = urlsplit(limpo)
    except ValueError as erro:
        raise EnderecoInvalido from erro
    if (
        len(limpo) > TAMANHO_DO_ENDERECO
        or any(c.isspace() for c in limpo)
        or partes.scheme.lower() not in ("http", "https")
        or not partes.netloc
        or "@" in partes.netloc
    ):
        raise EnderecoInvalido
    # Número longo é comum em endereço (artigo, DOI); e-mail não.
    if tem_email(unquote(limpo)):
        raise DadoPessoalNoCurso
    return limpo


class Curso:
    """Disciplina ou curso. Nada é apagado: o que sai fica marcado e pode voltar."""

    def __init__(
        self,
        *,
        id: CursoId,
        dados: DadosDoCurso,
        criado_em: datetime,
        removido_em: datetime | None = None,
        modulos: Sequence[Modulo] = (),
    ) -> None:
        self._id = id
        self._dados = dados
        self._criado_em = exigir_fuso(criado_em)
        self._removido_em = removido_em
        self._modulos = list(modulos)

    @property
    def id(self) -> CursoId:
        return self._id

    @property
    def dados(self) -> DadosDoCurso:
        return self._dados

    @property
    def criado_em(self) -> datetime:
        return self._criado_em

    @property
    def removido_em(self) -> datetime | None:
        return self._removido_em

    @property
    def removido(self) -> bool:
        return self._removido_em is not None

    @property
    def modulos(self) -> tuple[Modulo, ...]:
        """Na ordem do curso, inclusive os removidos."""
        return tuple(self._modulos)

    def tem_o_mesmo_nome(self, nome: str) -> bool:
        return chave(self._dados.nome) == chave(nome)

    def editar(self, dados: DadosDoCurso) -> None:
        self._exigir_presente()
        self._dados = dados

    def remover(self, instante: datetime) -> None:
        if self._removido_em is None:
            self._removido_em = exigir_fuso(instante)

    def restaurar(self) -> None:
        self._removido_em = None

    def modulo(self, modulo_id: ModuloId) -> Modulo | None:
        return next((m for m in self._modulos if m.id == modulo_id), None)

    def adicionar_modulo(self, modulo_id: ModuloId, nome: str) -> None:
        self._exigir_presente()
        nome = _texto(nome, "O nome do módulo", TAMANHO_DO_MODULO)
        self._exigir_nome_livre(nome, modulo_id)
        self._modulos.append(Modulo(id=modulo_id, nome=nome))

    def renomear_modulo(self, modulo: Modulo, nome: str) -> None:
        self._exigir_presente()
        nome = _texto(nome, "O nome do módulo", TAMANHO_DO_MODULO)
        self._exigir_nome_livre(nome, modulo.id)
        self._trocar(replace(modulo, nome=nome))

    def remover_modulo(self, modulo: Modulo, instante: datetime) -> None:
        self._exigir_presente()
        if not modulo.removido:
            self._trocar(replace(modulo, removido_em=exigir_fuso(instante)))

    def restaurar_modulo(self, modulo: Modulo) -> None:
        self._exigir_presente()
        self._exigir_nome_livre(modulo.nome, modulo.id)
        self._trocar(replace(modulo, removido_em=None))

    def adicionar_material(
        self, modulo: Modulo, material_id: MaterialId, dados: DadosDoMaterial
    ) -> None:
        self._exigir_modulo_presente(modulo)
        self._exigir_titulo_livre(modulo, dados.titulo, material_id)
        novo = Material(id=material_id, dados=dados)
        self._trocar(replace(modulo, materiais=(*modulo.materiais, novo)))

    def editar_material(self, modulo: Modulo, material: Material, dados: DadosDoMaterial) -> None:
        self._exigir_modulo_presente(modulo)
        self._exigir_titulo_livre(modulo, dados.titulo, material.id)
        self._trocar_material(modulo, replace(material, dados=dados))

    def remover_material(self, modulo: Modulo, material: Material, instante: datetime) -> None:
        self._exigir_modulo_presente(modulo)
        if not material.removido:
            self._trocar_material(modulo, replace(material, removido_em=exigir_fuso(instante)))

    def restaurar_material(self, modulo: Modulo, material: Material) -> None:
        self._exigir_modulo_presente(modulo)
        self._exigir_titulo_livre(modulo, material.dados.titulo, material.id)
        self._trocar_material(modulo, replace(material, removido_em=None))

    def _trocar_material(self, modulo: Modulo, material: Material) -> None:
        materiais = tuple(material if m.id == material.id else m for m in modulo.materiais)
        self._trocar(replace(modulo, materiais=materiais))

    def _exigir_titulo_livre(self, modulo: Modulo, titulo: str, menos: MaterialId) -> None:
        if any(
            chave(m.dados.titulo) == chave(titulo)
            for m in modulo.materiais
            if not m.removido and m.id != menos
        ):
            raise MaterialRepetido

    def _exigir_modulo_presente(self, modulo: Modulo) -> None:
        self._exigir_presente()
        if modulo.removido:
            raise ModuloRemovido

    def ligar_conceitos(self, modulo: Modulo, conceitos: frozenset[ConceitoId]) -> None:
        """Passam a ser exatamente estes. Desligar não mexe no conceito nem nos cards."""
        self._exigir_modulo_presente(modulo)
        if self._dados.so_acompanhar and conceitos:
            raise CursoSoAcompanha
        self._trocar(replace(modulo, conceitos=conceitos))

    def conceitos_ligados(self) -> frozenset[ConceitoId]:
        """Os dos módulos que não foram removidos."""
        return frozenset().union(*(m.conceitos for m in self._modulos if not m.removido))

    def _trocar(self, modulo: Modulo) -> None:
        self._modulos = [modulo if m.id == modulo.id else m for m in self._modulos]

    def _exigir_nome_livre(self, nome: str, menos: ModuloId) -> None:
        if any(
            chave(m.nome) == chave(nome) for m in self._modulos if not m.removido and m.id != menos
        ):
            raise ModuloRepetido

    def _exigir_presente(self) -> None:
        if self.removido:
            raise CursoRemovido
