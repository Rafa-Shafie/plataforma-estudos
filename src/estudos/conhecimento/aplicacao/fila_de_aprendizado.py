"""Casos de uso da fila: registrar, consultar, mudar e descartar (ADRs 0047 e 0050)."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.aplicacao.erros import ItemDaFilaNaoEncontrado, ItensDemaisNaFila
from estudos.conhecimento.aplicacao.portas import RepositorioDaFila, RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.busca import tem_as_palavras
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.fila_de_aprendizado import (
    Andamento,
    ItemDaFila,
    ItemId,
    Origem,
    Prioridade,
    TipoDeOrigem,
    mesmo_nome,
    ordem_na_fila,
    parecido_na_fila,
)

MAXIMO_DE_ITENS_POR_PEDIDO = 20
MAXIMO_NA_CONSULTA = 100
"""Quantos itens o assistente recebe de uma vez. A PWA vê todos."""


class Desfecho(StrEnum):
    CRIADO = "criado"
    JA_NA_FILA = "ja_na_fila"
    REABERTO = "reaberto"
    APROFUNDADO = "aprofundado"
    PARECIDO = "parecido"
    """Não foi criado: há um item de nome parecido, e quem pediu precisa dizer se é outro."""
    DESCARTADO = "descartado"
    """Não foi criado: o Rafael descartou esse assunto."""


@dataclass(frozen=True)
class PedidoDeAprendizado:
    nome: str
    area: str
    prioridade: Prioridade
    origem_tipo: TipoDeOrigem
    contexto: str
    origem_detalhe: str | None = None
    aprofundar: bool = False
    confirmo_que_e_diferente: bool = False


@dataclass(frozen=True)
class ItemListado:
    item_id: ItemId
    nome: str
    area: str
    prioridade: Prioridade
    andamento: Andamento
    origem_tipo: TipoDeOrigem
    origem_detalhe: str | None
    contexto: str
    aprofundamento: str | None
    registrado_em: datetime
    conceito_id: ConceitoId | None
    """O conceito de mesmo nome que já existe no Sabiá, se houver."""
    descartado_em: datetime | None


@dataclass(frozen=True)
class Registro:
    nome: str
    """O nome como veio no pedido."""
    desfecho: Desfecho
    item: ItemListado
    """O item criado ou achado; em `parecido` e `descartado`, o que já existia."""


@dataclass(frozen=True)
class FilaConsultada:
    itens: tuple[ItemListado, ...]
    ficaram_de_fora: int
    descartados: tuple[ItemListado, ...]
    """Todos, do descarte mais recente ao mais antigo, seja qual for o filtro."""


class RegistrarNaFila:
    def __init__(
        self,
        *,
        fila: RepositorioDaFila,
        conceitos: RepositorioDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._fila = fila
        self._conceitos = conceitos
        self._ids = ids
        self._relogio = relogio

    def executar(self, pedidos: Sequence[PedidoDeAprendizado]) -> tuple[Registro, ...]:
        if len(pedidos) > MAXIMO_DE_ITENS_POR_PEDIDO:
            raise ItensDemaisNaFila(
                f"No máximo {MAXIMO_DE_ITENS_POR_PEDIDO} itens por vez: mande em partes."
            )
        self._fila.travar()
        agora = self._relogio.agora()
        fila = {item.id: item for item in self._fila.listar()}
        feitos: list[tuple[str, Desfecho, ItemDaFila]] = []
        gravar: dict[ItemId, ItemDaFila] = {}
        for pedido in pedidos:
            # O pedido é conferido inteiro mesmo quando o assunto já está na fila.
            novo = ItemDaFila.registrar(
                id=ItemId(self._ids.novo()),
                nome=pedido.nome,
                area=pedido.area,
                prioridade=pedido.prioridade,
                origem=Origem(pedido.origem_tipo, pedido.origem_detalhe),
                contexto=pedido.contexto,
                agora=agora,
            )
            desfecho, item = _decidir(novo, pedido, tuple(fila.values()))
            if desfecho in (Desfecho.CRIADO, Desfecho.REABERTO, Desfecho.APROFUNDADO):
                fila[item.id] = gravar[item.id] = item
            feitos.append((pedido.nome, desfecho, item))
        # Só grava depois de conferir todos: um item inválido não deixa metade do pedido.
        for item in gravar.values():
            self._fila.salvar(item)
        conceitos = _conceitos(self._conceitos)
        return tuple(
            Registro(nome=nome, desfecho=desfecho, item=_listado(item, conceitos))
            for nome, desfecho, item in feitos
        )


class ConsultarFila:
    def __init__(self, *, fila: RepositorioDaFila, conceitos: RepositorioDeConceitos) -> None:
        self._fila = fila
        self._conceitos = conceitos

    def executar(
        self,
        *,
        andamentos: Collection[Andamento] | None = None,
        prioridade: Prioridade | None = None,
        termo: str | None = None,
        limite: int | None = None,
    ) -> FilaConsultada:
        todos = self._fila.listar()
        itens = sorted(
            (
                item
                for item in todos
                if not item.descartado
                and (andamentos is None or item.andamento in andamentos)
                and (prioridade is None or item.prioridade is prioridade)
                and (termo is None or tem_as_palavras(f"{item.nome} {item.area}", termo))
            ),
            key=ordem_na_fila,
        )
        mostrados = itens if limite is None else itens[:limite]
        descartados = sorted(
            (item for item in todos if item.descartado_em is not None),
            key=lambda item: (item.descartado_em, item.id),
            reverse=True,
        )
        conceitos = _conceitos(self._conceitos)
        return FilaConsultada(
            itens=tuple(_listado(item, conceitos) for item in mostrados),
            ficaram_de_fora=len(itens) - len(mostrados),
            descartados=tuple(_listado(item, conceitos) for item in descartados),
        )


class MudarItemDaFila:
    """Só o Rafael chama, pela PWA: não há ferramenta MCP para isto."""

    def __init__(self, *, fila: RepositorioDaFila) -> None:
        self._fila = fila

    def executar(
        self,
        *,
        item_id: ItemId,
        prioridade: Prioridade | None = None,
        andamento: Andamento | None = None,
    ) -> None:
        item = self._fila.obter(item_id)
        if item is None:
            raise ItemDaFilaNaoEncontrado("Esse item não está na fila.")
        if prioridade is not None:
            item.priorizar(prioridade)
        if andamento is not None:
            item.mudar_andamento(andamento)
        self._fila.salvar(item)


class DescartarItemDaFila:
    """Só o Rafael chama, pela PWA: não há ferramenta MCP para isto (ADR 0050)."""

    def __init__(self, *, fila: RepositorioDaFila, relogio: Relogio) -> None:
        self._fila = fila
        self._relogio = relogio

    def executar(self, *, item_id: ItemId) -> None:
        item = _travar_e_obter(self._fila, item_id)
        item.descartar(self._relogio.agora())
        self._fila.salvar(item)


class RestaurarItemDaFila:
    """Desfaz o descarte. Só o Rafael chama, pela PWA."""

    def __init__(self, *, fila: RepositorioDaFila) -> None:
        self._fila = fila

    def executar(self, *, item_id: ItemId) -> None:
        item = _travar_e_obter(self._fila, item_id)
        item.restaurar()
        self._fila.salvar(item)


def _travar_e_obter(fila: RepositorioDaFila, item_id: ItemId) -> ItemDaFila:
    # A mesma trava do registro: um não sobrescreve o que o outro acabou de gravar.
    fila.travar()
    item = fila.obter(item_id)
    if item is None:
        raise ItemDaFilaNaoEncontrado("Esse item não está na fila.")
    return item


def _decidir(
    novo: ItemDaFila, pedido: PedidoDeAprendizado, fila: Sequence[ItemDaFila]
) -> tuple[Desfecho, ItemDaFila]:
    mesmo = next(
        (item for item in fila if not item.descartado and item.e_o_mesmo_assunto(novo)), None
    )
    if mesmo is not None:
        if not pedido.aprofundar:
            return Desfecho.JA_NA_FILA, mesmo
        reabriu = mesmo.aprofundar(pedido.contexto)
        return (Desfecho.REABERTO if reabriu else Desfecho.APROFUNDADO), mesmo
    # O nome descartado não volta, nem com outra área nem insistindo que é outro (ADR 0050).
    recusado = next(
        (item for item in fila if item.descartado and mesmo_nome(item.nome, novo.nome)), None
    )
    if recusado is not None:
        return Desfecho.DESCARTADO, recusado
    if not pedido.confirmo_que_e_diferente:
        parecido = parecido_na_fila(novo, fila)
        if parecido is not None:
            return Desfecho.PARECIDO, parecido
    return Desfecho.CRIADO, novo


def _conceitos(repositorio: RepositorioDeConceitos) -> tuple[Conceito, ...]:
    return tuple(
        conceito
        for situacao in (SituacaoDeAprovacao.APROVADO, SituacaoDeAprovacao.PROPOSTO)
        for conceito in repositorio.listar(situacao=situacao)
    )


def _conceito_de(item: ItemDaFila, conceitos: Sequence[Conceito]) -> ConceitoId | None:
    """O de mesmo nome e área; se só um tiver o nome, ele. Na dúvida, nenhum."""
    com_o_nome = [c for c in conceitos if mesmo_nome(c.nome, item.nome)]
    da_area = [c for c in com_o_nome if c.area is not None and mesmo_nome(c.area, item.area)]
    candidatos = da_area or com_o_nome
    return candidatos[0].id if len(candidatos) == 1 else None


def _listado(item: ItemDaFila, conceitos: Sequence[Conceito]) -> ItemListado:
    return ItemListado(
        item_id=item.id,
        nome=item.nome,
        area=item.area,
        prioridade=item.prioridade,
        andamento=item.andamento,
        origem_tipo=item.origem.tipo,
        origem_detalhe=item.origem.detalhe,
        contexto=item.contexto,
        aprofundamento=item.aprofundamento,
        registrado_em=item.registrado_em,
        conceito_id=_conceito_de(item, conceitos),
        descartado_em=item.descartado_em,
    )
