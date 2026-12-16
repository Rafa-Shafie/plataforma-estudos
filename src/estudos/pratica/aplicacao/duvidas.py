"""Casos de uso do diário de dúvidas: anotar, consultar, resolver e descartar (ADR 0053)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.erros import (
    ConceitoDescartado,
    ConceitoInexistente,
    DuvidaNaoEncontrada,
    DuvidasDemais,
)
from estudos.pratica.aplicacao.portas import RepositorioDeDuvidas
from estudos.pratica.dominio.duvida import (
    DeOnde,
    Duvida,
    DuvidaId,
    OrigemDaDuvida,
    achar_repetida,
)

MAXIMO_DE_DUVIDAS_POR_PEDIDO = 20
MAXIMO_NA_CONSULTA = 100
"""Quantas dúvidas o assistente recebe de cada lista. A PWA vê todas."""


class DesfechoDaDuvida(StrEnum):
    CRIADA = "criada"
    JA_REGISTRADA = "ja_registrada"
    """A mesma pergunta já está no diário, aberta ou resolvida: nada mudou."""
    DESCARTADA = "descartada"
    """Não foi criada: o Rafael descartou essa pergunta."""


@dataclass(frozen=True)
class PedidoDeDuvida:
    pergunta: str
    origem_tipo: OrigemDaDuvida
    origem_detalhe: str | None = None
    conceito_id: ConceitoId | None = None


@dataclass(frozen=True)
class DuvidaListada:
    duvida_id: DuvidaId
    pergunta: str
    origem_tipo: OrigemDaDuvida
    origem_detalhe: str | None
    conceito_id: ConceitoId | None
    conceito: str | None
    """O nome do conceito ligado, se houver."""
    registrada_em: datetime
    resolvida_em: datetime | None
    entendimento: str | None
    descartada_em: datetime | None


@dataclass(frozen=True)
class RegistroDeDuvida:
    desfecho: DesfechoDaDuvida
    duvida: DuvidaListada
    """A criada; em `ja_registrada` e `descartada`, a que já existia."""


@dataclass(frozen=True)
class DiarioConsultado:
    abertas: tuple[DuvidaListada, ...]
    """Da mais nova à mais antiga."""
    resolvidas: tuple[DuvidaListada, ...]
    """Da resolvida há menos tempo à há mais."""
    descartadas: tuple[DuvidaListada, ...]
    ficaram_de_fora: int


class RegistrarDuvidas:
    def __init__(
        self,
        *,
        duvidas: RepositorioDeDuvidas,
        conceitos: ConsultaDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._duvidas = duvidas
        self._conceitos = conceitos
        self._ids = ids
        self._relogio = relogio

    def executar(self, pedidos: Sequence[PedidoDeDuvida]) -> tuple[RegistroDeDuvida, ...]:
        if len(pedidos) > MAXIMO_DE_DUVIDAS_POR_PEDIDO:
            raise DuvidasDemais(
                f"No máximo {MAXIMO_DE_DUVIDAS_POR_PEDIDO} dúvidas por vez: mande em partes."
            )
        self._duvidas.travar()
        agora = self._relogio.agora()
        existentes = list(self._duvidas.listar())
        novas: list[Duvida] = []
        feitos: list[tuple[DesfechoDaDuvida, Duvida]] = []
        for pedido in pedidos:
            # O pedido é conferido inteiro mesmo quando a pergunta já existe.
            self._conferir_conceito(pedido.conceito_id)
            nova = Duvida.registrar(
                id=DuvidaId(self._ids.novo()),
                pergunta=pedido.pergunta,
                origem=DeOnde(pedido.origem_tipo, pedido.origem_detalhe),
                conceito_id=pedido.conceito_id,
                agora=agora,
            )
            repetida = achar_repetida(nova.pergunta, existentes)
            if repetida is None:
                existentes.append(nova)
                novas.append(nova)
                feitos.append((DesfechoDaDuvida.CRIADA, nova))
            elif repetida.descartada:
                feitos.append((DesfechoDaDuvida.DESCARTADA, repetida))
            else:
                feitos.append((DesfechoDaDuvida.JA_REGISTRADA, repetida))
        # Só grava depois de conferir todos: um pedido inválido não deixa metade anotada.
        for duvida in novas:
            self._duvidas.salvar(duvida)
        listadas = _listar(self._conceitos, [duvida for _, duvida in feitos])
        return tuple(
            RegistroDeDuvida(desfecho=desfecho, duvida=listada)
            for (desfecho, _), listada in zip(feitos, listadas, strict=True)
        )

    def _conferir_conceito(self, conceito_id: ConceitoId | None) -> None:
        if conceito_id is None:
            return
        situacao = self._conceitos.situacao_do(conceito_id)
        if situacao is None:
            raise ConceitoInexistente(conceito_id)
        if situacao is SituacaoDeAprovacao.DESCARTADO:
            raise ConceitoDescartado(conceito_id)


class ConsultarDuvidas:
    def __init__(self, *, duvidas: RepositorioDeDuvidas, conceitos: ConsultaDeConceitos) -> None:
        self._duvidas = duvidas
        self._conceitos = conceitos

    def executar(self, *, limite: int | None = None) -> DiarioConsultado:
        todas = list(self._duvidas.listar())
        abertas = sorted(
            (d for d in todas if not d.descartada and not d.resolvida),
            key=lambda d: (d.registrada_em, d.id),
            reverse=True,
        )
        resolvidas = sorted(
            (d for d in todas if not d.descartada and d.resolvida_em is not None),
            key=lambda d: (d.resolvida_em, d.id),
            reverse=True,
        )
        descartadas = sorted(
            (d for d in todas if d.descartada_em is not None),
            key=lambda d: (d.descartada_em, d.id),
            reverse=True,
        )
        mostradas = [abertas[:limite], resolvidas[:limite]]
        fora = len(abertas) + len(resolvidas) - sum(len(lista) for lista in mostradas)
        return DiarioConsultado(
            abertas=tuple(_listar(self._conceitos, mostradas[0])),
            resolvidas=tuple(_listar(self._conceitos, mostradas[1])),
            descartadas=tuple(_listar(self._conceitos, descartadas)),
            ficaram_de_fora=fora,
        )


class ResolverDuvida:
    """Só o Rafael chama, pela PWA: não há ferramenta MCP para isto."""

    def __init__(self, *, duvidas: RepositorioDeDuvidas, relogio: Relogio) -> None:
        self._duvidas = duvidas
        self._relogio = relogio

    def executar(self, *, duvida_id: DuvidaId, entendimento: str | None = None) -> None:
        duvida = _travar_e_obter(self._duvidas, duvida_id)
        duvida.resolver(self._relogio.agora(), entendimento)
        self._duvidas.salvar(duvida)


class ReabrirDuvida:
    def __init__(self, *, duvidas: RepositorioDeDuvidas) -> None:
        self._duvidas = duvidas

    def executar(self, *, duvida_id: DuvidaId) -> None:
        duvida = _travar_e_obter(self._duvidas, duvida_id)
        duvida.reabrir()
        self._duvidas.salvar(duvida)


class DescartarDuvida:
    """Só o Rafael chama, pela PWA: não há ferramenta MCP para isto."""

    def __init__(self, *, duvidas: RepositorioDeDuvidas, relogio: Relogio) -> None:
        self._duvidas = duvidas
        self._relogio = relogio

    def executar(self, *, duvida_id: DuvidaId) -> None:
        duvida = _travar_e_obter(self._duvidas, duvida_id)
        duvida.descartar(self._relogio.agora())
        self._duvidas.salvar(duvida)


class RestaurarDuvida:
    def __init__(self, *, duvidas: RepositorioDeDuvidas) -> None:
        self._duvidas = duvidas

    def executar(self, *, duvida_id: DuvidaId) -> None:
        duvida = _travar_e_obter(self._duvidas, duvida_id)
        duvida.restaurar()
        self._duvidas.salvar(duvida)


def _travar_e_obter(repositorio: RepositorioDeDuvidas, duvida_id: DuvidaId) -> Duvida:
    repositorio.travar()
    duvida = repositorio.obter(duvida_id)
    if duvida is None:
        raise DuvidaNaoEncontrada()
    return duvida


def _listar(conceitos: ConsultaDeConceitos, duvidas: Sequence[Duvida]) -> list[DuvidaListada]:
    nomes = conceitos.resumos({d.conceito_id for d in duvidas if d.conceito_id is not None})
    return [
        DuvidaListada(
            duvida_id=d.id,
            pergunta=d.pergunta,
            origem_tipo=d.origem.tipo,
            origem_detalhe=d.origem.detalhe,
            conceito_id=d.conceito_id,
            conceito=None
            if d.conceito_id is None or d.conceito_id not in nomes
            else nomes[d.conceito_id].nome,
            registrada_em=d.registrada_em,
            resolvida_em=d.resolvida_em,
            entendimento=d.entendimento,
            descartada_em=d.descartada_em,
        )
        for d in duvidas
    ]
