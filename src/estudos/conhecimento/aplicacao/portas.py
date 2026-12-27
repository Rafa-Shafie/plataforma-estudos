"""Portas de saída de Conhecimento."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Protocol

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.espaco import Espaco
from estudos.conhecimento.dominio.fila_de_aprendizado import ItemDaFila, ItemId
from estudos.conhecimento.dominio.prerequisito import Prerequisito


class RepositorioDeConceitos(Protocol):
    def obter(self, conceito_id: ConceitoId) -> Conceito | None: ...

    def obter_varios(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Conceito]:
        """Os conceitos pedidos que existem, em qualquer ordem."""
        ...

    def salvar(self, conceito: Conceito) -> None: ...

    def travar_propostas(self) -> None:
        """Até o fim da transação, ninguém mais procura repetido e cria ao mesmo tempo."""
        ...

    def listar(self, *, situacao: SituacaoDeAprovacao) -> Sequence[Conceito]:
        """Os conceitos naquela situação, por nome (sem diferenciar maiúsculas) e depois por id."""
        ...


class RepositorioDaFila(Protocol):
    """A fila de aprendizado (ADR 0047)."""

    def travar(self) -> None:
        """Até o fim da transação, ninguém mais procura repetido e registra ao mesmo tempo."""
        ...

    def obter(self, item_id: ItemId) -> ItemDaFila | None: ...

    def salvar(self, item: ItemDaFila) -> None: ...

    def listar(self) -> Sequence[ItemDaFila]:
        """Todos os itens, do mais antigo ao mais novo e depois por id."""
        ...


class RepositorioDePrerequisitos(Protocol):
    """As ligações "A precisa de B" (ADR 0062), inclusive as removidas."""

    def travar(self) -> None:
        """Até o fim da transação, ninguém mais confere o ciclo e liga ao mesmo tempo."""
        ...

    def obter(
        self, conceito_id: ConceitoId, prerequisito_id: ConceitoId
    ) -> Prerequisito | None: ...

    def salvar(self, prerequisito: Prerequisito) -> None:
        """Um par de conceitos tem uma ligação só: salvar de novo a substitui."""
        ...

    def listar(self) -> Sequence[Prerequisito]:
        """Todas, pela ordem dos identificadores."""
        ...


class RepositorioDeEspacos(Protocol):
    """Os espaços e as áreas de cada um (ADR 0064)."""

    def listar(self) -> Sequence[Espaco]:
        """Na ordem do Rafael; empate pelo id. O padrão está sempre aqui."""
        ...

    def salvar(self, espaco: Espaco) -> None: ...

    def remover(self, espaco_id: EspacoId) -> None:
        """Tira o espaço e solta as áreas que eram dele."""
        ...

    def areas(self) -> Mapping[str, EspacoId]:
        """O espaço de cada área que tem um, pela chave da área."""
        ...

    def dar_area(self, area: str, espaco_id: EspacoId) -> None:
        """Uma área é de um espaço só: dar a outro a tira do anterior."""
        ...
