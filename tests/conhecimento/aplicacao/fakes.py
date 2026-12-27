"""Fakes dos repositórios de Conhecimento."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from copy import copy
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.espaco import Espaco
from estudos.conhecimento.dominio.fila_de_aprendizado import ItemDaFila, ItemId
from estudos.conhecimento.dominio.prerequisito import Prerequisito


class RepositorioDeConceitosEmMemoria:
    def __init__(self) -> None:
        self._conceitos: dict[ConceitoId, Conceito] = {}

    def travar_propostas(self) -> None:
        pass  # não há concorrência em memória

    def obter(self, conceito_id: ConceitoId) -> Conceito | None:
        return self._conceitos.get(conceito_id)

    def obter_varios(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Conceito]:
        return [self._conceitos[i] for i in set(conceito_ids) if i in self._conceitos]

    def salvar(self, conceito: Conceito) -> None:
        self._conceitos[conceito.id] = conceito

    def listar(self, *, situacao: SituacaoDeAprovacao) -> Sequence[Conceito]:
        na_situacao = [c for c in self._conceitos.values() if c.situacao is situacao]
        return sorted(na_situacao, key=lambda conceito: (conceito.nome.casefold(), conceito.id))


class RepositorioDeEspacosEmMemoria:
    """Já nasce com o espaço padrão, como o banco depois da migração."""

    def __init__(self) -> None:
        padrao = Espaco(id=EspacoId(UUID(int=64_000)), nome="Tecnologia", ordem=0, padrao=True)
        self._espacos: dict[EspacoId, Espaco] = {padrao.id: padrao}
        self._areas: dict[str, EspacoId] = {}

    def listar(self) -> Sequence[Espaco]:
        return sorted(self._espacos.values(), key=lambda espaco: (espaco.ordem, espaco.id))

    def salvar(self, espaco: Espaco) -> None:
        self._espacos[espaco.id] = espaco

    def remover(self, espaco_id: EspacoId) -> None:
        self._espacos.pop(espaco_id, None)
        self._areas = {a: dono for a, dono in self._areas.items() if dono != espaco_id}

    def areas(self) -> Mapping[str, EspacoId]:
        return dict(self._areas)

    def dar_area(self, area: str, espaco_id: EspacoId) -> None:
        self._areas[area] = espaco_id


class RepositorioDaFilaEmMemoria:
    """Guarda cópias, como o banco: mudar o item sem salvar não muda o que está guardado."""

    def __init__(self) -> None:
        self._itens: dict[ItemId, ItemDaFila] = {}

    def travar(self) -> None:
        pass  # não há concorrência em memória

    def obter(self, item_id: ItemId) -> ItemDaFila | None:
        item = self._itens.get(item_id)
        return None if item is None else copy(item)

    def salvar(self, item: ItemDaFila) -> None:
        self._itens[item.id] = copy(item)

    def listar(self) -> Sequence[ItemDaFila]:
        em_ordem = sorted(self._itens.values(), key=lambda item: (item.registrado_em, item.id))
        return [copy(item) for item in em_ordem]


class RepositorioDePrerequisitosEmMemoria:
    def __init__(self) -> None:
        self._ligacoes: dict[tuple[ConceitoId, ConceitoId], Prerequisito] = {}

    def travar(self) -> None:
        """Em memória não há concorrência."""

    def obter(self, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> Prerequisito | None:
        return self._ligacoes.get((conceito_id, prerequisito_id))

    def salvar(self, prerequisito: Prerequisito) -> None:
        self._ligacoes[prerequisito.conceito_id, prerequisito.prerequisito_id] = prerequisito

    def listar(self) -> Sequence[Prerequisito]:
        return [self._ligacoes[par] for par in sorted(self._ligacoes)]
