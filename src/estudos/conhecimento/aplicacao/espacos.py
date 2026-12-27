"""Casos de uso dos espaços (ADR 0064). Só o Rafael os muda, pela PWA; o MCP não."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.conhecimento.aplicacao.erros import (
    AreaSemConceito,
    EspacoNaoEncontrado,
    EspacoNaoPodeSair,
    NomeDeEspacoRepetido,
    OrdemDeEspacosInvalida,
)
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos, RepositorioDeEspacos
from estudos.conhecimento.contratos.conceito import SituacaoDeAprovacao
from estudos.conhecimento.contratos.espaco import EspacoId, ResumoDeEspaco
from estudos.conhecimento.dominio.busca import chave
from estudos.conhecimento.dominio.espaco import DivisaoEmEspacos, Espaco


@dataclass(frozen=True)
class AreaDoEspaco:
    area: str
    conceitos: int


@dataclass(frozen=True)
class EspacoListado:
    espaco_id: EspacoId
    nome: str
    padrao: bool
    areas: tuple[AreaDoEspaco, ...]
    """As que têm conceito proposto ou aprovado, por nome, como estão escritas."""


class ConsultaDeEspacosPeloRepositorio:
    """Cumpre `ConsultaDeEspacos` (contratos) lendo o repositório do próprio contexto."""

    def __init__(self, *, espacos: RepositorioDeEspacos) -> None:
        self._espacos = espacos

    def listar(self) -> Sequence[ResumoDeEspaco]:
        return [
            ResumoDeEspaco(espaco_id=e.id, nome=e.nome, padrao=e.padrao)
            for e in self._espacos.listar()
        ]

    def das_areas(self, areas: Collection[str | None]) -> Mapping[str | None, EspacoId]:
        divisao = _divisao(self._espacos)
        return {area: divisao.da_area(area) for area in areas}


class ListarEspacos:
    def __init__(self, *, espacos: RepositorioDeEspacos, conceitos: RepositorioDeConceitos) -> None:
        self._espacos = espacos
        self._conceitos = conceitos

    def executar(self) -> tuple[EspacoListado, ...]:
        divisao = _divisao(self._espacos)
        conceitos_por_area = _conceitos_por_area(self._conceitos)
        em_ordem = sorted(conceitos_por_area, key=lambda area: (chave(area), area))
        return tuple(
            EspacoListado(
                espaco_id=espaco.id,
                nome=espaco.nome,
                padrao=espaco.padrao,
                areas=tuple(
                    AreaDoEspaco(area=area, conceitos=conceitos_por_area[area])
                    for area in em_ordem
                    if divisao.da_area(area) == espaco.id
                ),
            )
            for espaco in divisao.espacos
        )


class CriarEspaco:
    def __init__(self, *, espacos: RepositorioDeEspacos, ids: GeradorDeIds) -> None:
        self._espacos = espacos
        self._ids = ids

    def executar(self, *, nome: str) -> EspacoId:
        """Cria no fim da lista e já lhe dá a área de mesmo nome, mesmo que ela não exista ainda."""
        existentes = self._espacos.listar()
        espaco = Espaco(
            id=EspacoId(self._ids.novo()),
            nome=nome,
            ordem=max((e.ordem for e in existentes), default=0) + 1,
        )
        _recusar_repetido(espaco.nome, existentes)
        self._espacos.salvar(espaco)
        self._espacos.dar_area(chave(espaco.nome), espaco.id)
        return espaco.id


class RenomearEspaco:
    def __init__(self, *, espacos: RepositorioDeEspacos) -> None:
        self._espacos = espacos

    def executar(self, *, espaco_id: EspacoId, nome: str) -> None:
        """Muda só o nome: as áreas continuam onde estão."""
        existentes = self._espacos.listar()
        espaco = _obter(espaco_id, existentes).com_nome(nome)
        _recusar_repetido(espaco.nome, [e for e in existentes if e.id != espaco_id])
        self._espacos.salvar(espaco)


class OrdenarEspacos:
    def __init__(self, *, espacos: RepositorioDeEspacos) -> None:
        self._espacos = espacos

    def executar(self, *, espaco_ids: Sequence[EspacoId]) -> None:
        existentes = {e.id: e for e in self._espacos.listar()}
        if len(espaco_ids) != len(existentes) or set(espaco_ids) != set(existentes):
            raise OrdemDeEspacosInvalida
        for posicao, espaco_id in enumerate(espaco_ids):
            self._espacos.salvar(existentes[espaco_id].na_posicao(posicao))


class TirarEspaco:
    def __init__(self, *, espacos: RepositorioDeEspacos, conceitos: RepositorioDeConceitos) -> None:
        self._espacos = espacos
        self._conceitos = conceitos

    def executar(self, *, espaco_id: EspacoId) -> None:
        divisao = _divisao(self._espacos)
        espaco = _obter(espaco_id, divisao.espacos)
        if espaco.padrao:
            raise EspacoNaoPodeSair("Este é o espaço padrão: ele recebe o que não tem espaço.")
        if any(divisao.da_area(area) == espaco_id for area in _conceitos_por_area(self._conceitos)):
            raise EspacoNaoPodeSair("Mova as áreas deste espaço para outro antes de tirá-lo.")
        self._espacos.remover(espaco_id)


class MoverArea:
    def __init__(self, *, espacos: RepositorioDeEspacos, conceitos: RepositorioDeConceitos) -> None:
        self._espacos = espacos
        self._conceitos = conceitos

    def executar(self, *, area: str, espaco_id: EspacoId) -> None:
        """Os conceitos e os cards vão junto; agenda e histórico não mudam."""
        espaco = _obter(espaco_id, self._espacos.listar())
        da_area = chave(area)
        if all(chave(existente) != da_area for existente in _conceitos_por_area(self._conceitos)):
            raise AreaSemConceito(area)
        self._espacos.dar_area(da_area, espaco.id)


def _divisao(espacos: RepositorioDeEspacos) -> DivisaoEmEspacos:
    return DivisaoEmEspacos(espacos=espacos.listar(), areas=espacos.areas())


def _conceitos_por_area(conceitos: RepositorioDeConceitos) -> Counter[str]:
    return Counter(
        conceito.area
        for situacao in (SituacaoDeAprovacao.PROPOSTO, SituacaoDeAprovacao.APROVADO)
        for conceito in conceitos.listar(situacao=situacao)
        if conceito.area is not None
    )


def _obter(espaco_id: EspacoId, espacos: Sequence[Espaco]) -> Espaco:
    for espaco in espacos:
        if espaco.id == espaco_id:
            return espaco
    raise EspacoNaoEncontrado(espaco_id)


def _recusar_repetido(nome: str, espacos: Sequence[Espaco]) -> None:
    if any(espaco.tem_o_nome(nome) for espaco in espacos):
        raise NomeDeEspacoRepetido(nome)
