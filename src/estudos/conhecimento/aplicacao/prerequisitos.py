"""Ligar, tirar e consultar pré-requisitos (ADR 0062).

O Rafael liga e tira pela PWA; o assistente só liga, e não recria o que ele tirou. Nada aqui
mexe em conceito, em card ou em agenda.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from estudos.conhecimento.aplicacao.erros import (
    CicloDePrerequisitos,
    ConceitoNaoEncontrado,
    PrerequisitoNaoEncontrado,
    PrerequisitosDemais,
)
from estudos.conhecimento.aplicacao.portas import (
    RepositorioDeConceitos,
    RepositorioDePrerequisitos,
)
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.contratos.prerequisito import LigacaoDePrerequisito
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.prerequisito import Prerequisito, fecharia_ciclo

MAXIMO_DE_LIGACOES_POR_PEDIDO = 100


class DesfechoDaLigacao(StrEnum):
    LIGADO = "ligado"
    JA_LIGADO = "ja_ligado"
    REMOVIDO_POR_ELE = "removido_por_ele"
    FECHARIA_CICLO = "fecharia_ciclo"
    CONCEITO_NAO_ENCONTRADO = "conceito_nao_encontrado"


@dataclass(frozen=True)
class PedidoDeLigacao:
    conceito_id: ConceitoId
    prerequisito_id: ConceitoId


@dataclass(frozen=True)
class LigacaoFeita:
    conceito_id: ConceitoId
    prerequisito_id: ConceitoId
    desfecho: DesfechoDaLigacao


@dataclass(frozen=True)
class ConceitoLigado:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao


@dataclass(frozen=True)
class PrerequisitosDoConceito:
    precisa_de: Sequence[ConceitoLigado]
    base_para: Sequence[ConceitoLigado]
    tirados: Sequence[ConceitoLigado]
    """Os pré-requisitos deste conceito que o Rafael tirou e pode devolver."""


@dataclass(frozen=True)
class Ligacao:
    conceito: ConceitoLigado
    prerequisito: ConceitoLigado


@dataclass(frozen=True)
class TodasAsLigacoes:
    ligadas: Sequence[Ligacao]
    tiradas: Sequence[Ligacao]


def _conceitos_vivos(
    conceitos: RepositorioDeConceitos, ids: set[ConceitoId]
) -> dict[ConceitoId, Conceito]:
    """Os que existem e não foram descartados: ligação com descartado não vale nem aparece."""
    return {
        conceito.id: conceito
        for conceito in conceitos.obter_varios(ids)
        if conceito.situacao is not SituacaoDeAprovacao.DESCARTADO
    }


def _ligacoes_vivas(
    prerequisitos: RepositorioDePrerequisitos, conceitos: RepositorioDeConceitos
) -> tuple[list[Prerequisito], dict[ConceitoId, Conceito]]:
    todas = prerequisitos.listar()
    vivos = _conceitos_vivos(
        conceitos, {i for p in todas for i in (p.conceito_id, p.prerequisito_id)}
    )
    return [p for p in todas if p.conceito_id in vivos and p.prerequisito_id in vivos], vivos


def _ligado(conceito: Conceito) -> ConceitoLigado:
    return ConceitoLigado(
        conceito_id=conceito.id,
        nome=conceito.nome,
        area=conceito.area,
        situacao=conceito.situacao,
    )


def _por_nome(conceito: ConceitoLigado) -> tuple[str, ConceitoId]:
    return conceito.nome.casefold(), conceito.conceito_id


class LigarPrerequisito:
    """O Rafael liga; se ele tinha tirado, a ligação volta."""

    def __init__(
        self,
        *,
        prerequisitos: RepositorioDePrerequisitos,
        conceitos: RepositorioDeConceitos,
    ) -> None:
        self._prerequisitos = prerequisitos
        self._conceitos = conceitos

    def executar(self, *, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> None:
        self._prerequisitos.travar()
        existentes = _conceitos_vivos(self._conceitos, {conceito_id, prerequisito_id})
        for pedido in (conceito_id, prerequisito_id):
            if pedido not in existentes:
                raise ConceitoNaoEncontrado(pedido)
        ligacoes, _ = _ligacoes_vivas(self._prerequisitos, self._conceitos)
        if fecharia_ciclo(ligacoes, conceito_id=conceito_id, prerequisito_id=prerequisito_id):
            raise CicloDePrerequisitos()
        self._prerequisitos.salvar(Prerequisito(conceito_id, prerequisito_id))


class TirarPrerequisito:
    def __init__(self, *, prerequisitos: RepositorioDePrerequisitos) -> None:
        self._prerequisitos = prerequisitos

    def executar(self, *, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> None:
        self._prerequisitos.travar()
        if self._prerequisitos.obter(conceito_id, prerequisito_id) is None:
            raise PrerequisitoNaoEncontrado()
        self._prerequisitos.salvar(Prerequisito(conceito_id, prerequisito_id, removido=True))


class LigarPrerequisitosDoAssistente:
    """Várias de uma vez, cada uma com o seu desfecho: uma recusada não derruba as outras."""

    def __init__(
        self,
        *,
        prerequisitos: RepositorioDePrerequisitos,
        conceitos: RepositorioDeConceitos,
    ) -> None:
        self._prerequisitos = prerequisitos
        self._conceitos = conceitos

    def executar(self, pedidos: Sequence[PedidoDeLigacao]) -> Sequence[LigacaoFeita]:
        if len(pedidos) > MAXIMO_DE_LIGACOES_POR_PEDIDO:
            raise PrerequisitosDemais(MAXIMO_DE_LIGACOES_POR_PEDIDO)
        self._prerequisitos.travar()
        return [LigacaoFeita(p.conceito_id, p.prerequisito_id, self._ligar(p)) for p in pedidos]

    def _ligar(self, pedido: PedidoDeLigacao) -> DesfechoDaLigacao:
        conceito_id, prerequisito_id = pedido.conceito_id, pedido.prerequisito_id
        ids = {conceito_id, prerequisito_id}
        if len(_conceitos_vivos(self._conceitos, ids)) < len(ids):
            return DesfechoDaLigacao.CONCEITO_NAO_ENCONTRADO
        atual = self._prerequisitos.obter(conceito_id, prerequisito_id)
        if atual is not None:
            return (
                DesfechoDaLigacao.REMOVIDO_POR_ELE
                if atual.removido
                else DesfechoDaLigacao.JA_LIGADO
            )
        ligacoes, _ = _ligacoes_vivas(self._prerequisitos, self._conceitos)
        if fecharia_ciclo(ligacoes, conceito_id=conceito_id, prerequisito_id=prerequisito_id):
            return DesfechoDaLigacao.FECHARIA_CICLO
        self._prerequisitos.salvar(Prerequisito(conceito_id, prerequisito_id))
        return DesfechoDaLigacao.LIGADO


class ConsultarPrerequisitos:
    def __init__(
        self,
        *,
        prerequisitos: RepositorioDePrerequisitos,
        conceitos: RepositorioDeConceitos,
    ) -> None:
        self._prerequisitos = prerequisitos
        self._conceitos = conceitos

    def do_conceito(self, conceito_id: ConceitoId) -> PrerequisitosDoConceito:
        if conceito_id not in _conceitos_vivos(self._conceitos, {conceito_id}):
            raise ConceitoNaoEncontrado(conceito_id)
        ligacoes, vivos = _ligacoes_vivas(self._prerequisitos, self._conceitos)
        dele = [p for p in ligacoes if p.conceito_id == conceito_id]
        return PrerequisitosDoConceito(
            precisa_de=sorted(
                (_ligado(vivos[p.prerequisito_id]) for p in dele if not p.removido), key=_por_nome
            ),
            base_para=sorted(
                (
                    _ligado(vivos[p.conceito_id])
                    for p in ligacoes
                    if p.prerequisito_id == conceito_id and not p.removido
                ),
                key=_por_nome,
            ),
            tirados=sorted(
                (_ligado(vivos[p.prerequisito_id]) for p in dele if p.removido), key=_por_nome
            ),
        )

    def ativas(self) -> Sequence[LigacaoDePrerequisito]:
        """O contrato publicado aos outros contextos."""
        ligacoes, _ = _ligacoes_vivas(self._prerequisitos, self._conceitos)
        return [
            LigacaoDePrerequisito(p.conceito_id, p.prerequisito_id)
            for p in ligacoes
            if not p.removido
        ]

    def todas(self, conceito_id: ConceitoId | None = None) -> TodasAsLigacoes:
        """Tudo, ou só as ligações em que o conceito aparece, de um lado ou do outro."""
        ligacoes, vivos = _ligacoes_vivas(self._prerequisitos, self._conceitos)
        if conceito_id is not None:
            ligacoes = [p for p in ligacoes if conceito_id in (p.conceito_id, p.prerequisito_id)]
        ordenadas = sorted(
            ligacoes,
            key=lambda p: (
                _por_nome(_ligado(vivos[p.conceito_id])),
                _por_nome(_ligado(vivos[p.prerequisito_id])),
            ),
        )

        def montar(removido: bool) -> list[Ligacao]:
            return [
                Ligacao(_ligado(vivos[p.conceito_id]), _ligado(vivos[p.prerequisito_id]))
                for p in ordenadas
                if p.removido is removido
            ]

        return TodasAsLigacoes(ligadas=montar(False), tiradas=montar(True))
