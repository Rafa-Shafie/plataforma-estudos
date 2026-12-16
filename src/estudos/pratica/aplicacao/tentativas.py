"""Casos de uso do caderno de erros: registrar, conferir, confirmar e descartar (ADR 0054)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import Protocol

from estudos.compartilhado.evento import PublicadorDeEventos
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
    ConceitoNaoAprovado,
    TentativaNaoEncontrada,
    TentativasDemais,
)
from estudos.pratica.aplicacao.portas import RepositorioDeTentativas
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro
from estudos.pratica.dominio.erros import TentativaInvalida
from estudos.pratica.dominio.tentativa import (
    Questao,
    SituacaoDaTentativa,
    Tentativa,
    achar_repetida,
)

MAXIMO_DE_TENTATIVAS_POR_PEDIDO = 60
"""Cabe um simulado inteiro."""
MAXIMO_NA_CONSULTA_DE_TENTATIVAS = 100
"""Quantas o assistente recebe de cada lista. A PWA vê todas."""


class CalendarioDaTentativa(Protocol):
    def dia_de_estudo(self, instante: datetime) -> date: ...


class DesfechoDaTentativa(StrEnum):
    CRIADA = "criada"
    JA_REGISTRADA = "ja_registrada"
    """A mesma questão, no mesmo dia, já está no caderno: nada mudou."""
    DESCARTADA = "descartada"
    """Não foi criada: o Rafael descartou essa questão."""


@dataclass(frozen=True)
class PedidoDeTentativa:
    fonte: Fonte
    atividade: str
    questao: int
    conceito_id: ConceitoId
    acertou: bool
    tipo_de_erro: TipoDeErro | None = None
    confianca: Confianca | None = None
    feita_em: date | None = None
    """Sem data, o dia de estudo de hoje."""


@dataclass(frozen=True)
class TentativaListada:
    tentativa_id: TentativaId
    fonte: Fonte
    atividade: str
    questao: int
    feita_em: date
    conceito_id: ConceitoId
    conceito: str | None
    conceito_aprovado: bool
    """Sem o conceito aprovado, não dá para confirmar."""
    acertou: bool
    tipo_de_erro: TipoDeErro | None
    confianca: Confianca | None
    situacao: SituacaoDaTentativa


@dataclass(frozen=True)
class RegistroDeTentativa:
    desfecho: DesfechoDaTentativa
    tentativa: TentativaListada


@dataclass(frozen=True)
class CadernoConsultado:
    """Cada lista, da atividade mais recente à mais antiga, por número de questão."""

    propostas: tuple[TentativaListada, ...]
    confirmadas: tuple[TentativaListada, ...]
    descartadas: tuple[TentativaListada, ...]
    ficaram_de_fora: int


class RegistrarTentativas:
    def __init__(
        self,
        *,
        tentativas: RepositorioDeTentativas,
        conceitos: ConsultaDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
        calendario: CalendarioDaTentativa,
    ) -> None:
        self._tentativas = tentativas
        self._conceitos = conceitos
        self._ids = ids
        self._relogio = relogio
        self._calendario = calendario

    def executar(self, pedidos: Sequence[PedidoDeTentativa]) -> tuple[RegistroDeTentativa, ...]:
        if len(pedidos) > MAXIMO_DE_TENTATIVAS_POR_PEDIDO:
            raise TentativasDemais(
                f"No máximo {MAXIMO_DE_TENTATIVAS_POR_PEDIDO} questões por vez: mande em partes."
            )
        self._tentativas.travar()
        agora = self._relogio.agora()
        hoje = self._calendario.dia_de_estudo(agora)
        existentes = list(self._tentativas.listar())
        novas: list[Tentativa] = []
        feitos: list[tuple[DesfechoDaTentativa, Tentativa]] = []
        for pedido in pedidos:
            _conferir_conceito(self._conceitos, pedido.conceito_id)
            feita_em = hoje if pedido.feita_em is None else pedido.feita_em
            if feita_em > hoje:
                raise TentativaInvalida("A data da atividade não pode ser no futuro.")
            nova = Tentativa(
                id=TentativaId(self._ids.novo()),
                questao=Questao(pedido.fonte, pedido.atividade, pedido.questao, feita_em),
                conceito_id=pedido.conceito_id,
                acertou=pedido.acertou,
                tipo_de_erro=pedido.tipo_de_erro,
                confianca=pedido.confianca,
                registrada_em=agora,
            )
            repetida = achar_repetida(nova.questao, existentes)
            if repetida is None:
                existentes.append(nova)
                novas.append(nova)
                feitos.append((DesfechoDaTentativa.CRIADA, nova))
            elif repetida.situacao is SituacaoDaTentativa.DESCARTADA:
                feitos.append((DesfechoDaTentativa.DESCARTADA, repetida))
            else:
                feitos.append((DesfechoDaTentativa.JA_REGISTRADA, repetida))
        # Só grava depois de conferir todas: um pedido inválido não deixa meia lista anotada.
        for tentativa in novas:
            self._tentativas.salvar(tentativa)
        listadas = _listar(self._conceitos, [tentativa for _, tentativa in feitos])
        return tuple(
            RegistroDeTentativa(desfecho=desfecho, tentativa=listada)
            for (desfecho, _), listada in zip(feitos, listadas, strict=True)
        )


class ConsultarTentativas:
    def __init__(
        self, *, tentativas: RepositorioDeTentativas, conceitos: ConsultaDeConceitos
    ) -> None:
        self._tentativas = tentativas
        self._conceitos = conceitos

    def executar(self, *, limite: int | None = None) -> CadernoConsultado:
        # Atividade mais recente antes; dentro dela, na ordem das questões.
        todas = sorted(
            self._tentativas.listar(),
            key=lambda t: (t.questao.atividade.casefold(), t.questao.fonte.value, t.questao.numero),
        )
        todas.sort(key=lambda t: t.questao.feita_em, reverse=True)
        por_situacao = {
            situacao: [t for t in todas if t.situacao is situacao]
            for situacao in SituacaoDaTentativa
        }
        mostradas = {situacao: lista[:limite] for situacao, lista in por_situacao.items()}
        fora = len(todas) - sum(len(lista) for lista in mostradas.values())
        return CadernoConsultado(
            propostas=self._listar(mostradas[SituacaoDaTentativa.PROPOSTA]),
            confirmadas=self._listar(mostradas[SituacaoDaTentativa.CONFIRMADA]),
            descartadas=self._listar(mostradas[SituacaoDaTentativa.DESCARTADA]),
            ficaram_de_fora=fora,
        )

    def _listar(self, tentativas: Sequence[Tentativa]) -> tuple[TentativaListada, ...]:
        return tuple(_listar(self._conceitos, tentativas))


class CorrigirTentativa:
    """Só o Rafael chama, pela PWA: não há ferramenta MCP para isto."""

    def __init__(
        self, *, tentativas: RepositorioDeTentativas, conceitos: ConsultaDeConceitos
    ) -> None:
        self._tentativas = tentativas
        self._conceitos = conceitos

    def executar(
        self,
        *,
        tentativa_id: TentativaId,
        conceito_id: ConceitoId,
        acertou: bool,
        tipo_de_erro: TipoDeErro | None,
    ) -> None:
        tentativa = _travar_e_obter(self._tentativas, tentativa_id)
        _conferir_conceito(self._conceitos, conceito_id)
        tentativa.corrigir(conceito_id=conceito_id, acertou=acertou, tipo_de_erro=tipo_de_erro)
        self._tentativas.salvar(tentativa)


class ConfirmarTentativas:
    """Só o Rafael chama, pela PWA. Várias de uma vez: ou todas, ou nenhuma."""

    def __init__(
        self,
        *,
        tentativas: RepositorioDeTentativas,
        conceitos: ConsultaDeConceitos,
        publicador: PublicadorDeEventos,
        relogio: Relogio,
    ) -> None:
        self._tentativas = tentativas
        self._conceitos = conceitos
        self._publicador = publicador
        self._relogio = relogio

    def executar(self, tentativa_ids: Sequence[TentativaId]) -> None:
        self._tentativas.travar()
        agora = self._relogio.agora()
        confirmadas = []
        for tentativa_id in dict.fromkeys(tentativa_ids):
            tentativa = self._tentativas.obter(tentativa_id)
            if tentativa is None:
                raise TentativaNaoEncontrada()
            situacao = self._conceitos.situacao_do(tentativa.conceito_id)
            if situacao is not SituacaoDeAprovacao.APROVADO:
                raise ConceitoNaoAprovado(tentativa.conceito_id)
            evento = tentativa.confirmar(agora)
            if evento is not None:
                confirmadas.append((tentativa, evento))
        for tentativa, _ in confirmadas:
            self._tentativas.salvar(tentativa)
        self._publicador.publicar([evento for _, evento in confirmadas])


class DescartarTentativa:
    """Só o Rafael chama, pela PWA: não há ferramenta MCP para isto."""

    def __init__(
        self,
        *,
        tentativas: RepositorioDeTentativas,
        publicador: PublicadorDeEventos,
        relogio: Relogio,
    ) -> None:
        self._tentativas = tentativas
        self._publicador = publicador
        self._relogio = relogio

    def executar(self, *, tentativa_id: TentativaId) -> None:
        tentativa = _travar_e_obter(self._tentativas, tentativa_id)
        evento = tentativa.descartar(self._relogio.agora())
        self._tentativas.salvar(tentativa)
        if evento is not None:
            self._publicador.publicar([evento])


class RestaurarTentativa:
    def __init__(self, *, tentativas: RepositorioDeTentativas) -> None:
        self._tentativas = tentativas

    def executar(self, *, tentativa_id: TentativaId) -> None:
        tentativa = _travar_e_obter(self._tentativas, tentativa_id)
        tentativa.restaurar()
        self._tentativas.salvar(tentativa)


def _travar_e_obter(repositorio: RepositorioDeTentativas, tentativa_id: TentativaId) -> Tentativa:
    repositorio.travar()
    tentativa = repositorio.obter(tentativa_id)
    if tentativa is None:
        raise TentativaNaoEncontrada()
    return tentativa


def _conferir_conceito(conceitos: ConsultaDeConceitos, conceito_id: ConceitoId) -> None:
    situacao = conceitos.situacao_do(conceito_id)
    if situacao is None:
        raise ConceitoInexistente(conceito_id)
    if situacao is SituacaoDeAprovacao.DESCARTADO:
        raise ConceitoDescartado(conceito_id)


def _listar(
    conceitos: ConsultaDeConceitos, tentativas: Sequence[Tentativa]
) -> list[TentativaListada]:
    resumos = conceitos.resumos({t.conceito_id for t in tentativas})
    listadas = []
    for t in tentativas:
        resumo = resumos.get(t.conceito_id)
        listadas.append(
            TentativaListada(
                tentativa_id=t.id,
                fonte=t.questao.fonte,
                atividade=t.questao.atividade,
                questao=t.questao.numero,
                feita_em=t.questao.feita_em,
                conceito_id=t.conceito_id,
                conceito=None if resumo is None else resumo.nome,
                conceito_aprovado=resumo is not None
                and resumo.situacao is SituacaoDeAprovacao.APROVADO,
                acertou=t.acertou,
                tipo_de_erro=t.tipo_de_erro,
                confianca=t.confianca,
                situacao=t.situacao,
            )
        )
    return listadas
