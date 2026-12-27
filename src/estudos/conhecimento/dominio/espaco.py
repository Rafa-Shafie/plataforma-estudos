"""Espaço: um conjunto de áreas que o Rafael estuda à parte (ADR 0064)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.busca import chave
from estudos.conhecimento.dominio.erros import NomeDeEspacoInvalido

TAMANHO_MAXIMO_DO_NOME_DO_ESPACO = 40


@dataclass(frozen=True)
class Espaco:
    id: EspacoId
    nome: str
    ordem: int
    padrao: bool = False
    """Recebe o que ainda não tem espaço. Há sempre um, e só um."""

    def __post_init__(self) -> None:
        limpo = " ".join(self.nome.split())
        if not limpo:
            raise NomeDeEspacoInvalido("O nome do espaço não pode ser vazio.")
        if len(limpo) > TAMANHO_MAXIMO_DO_NOME_DO_ESPACO:
            raise NomeDeEspacoInvalido(
                f"O nome do espaço passa de {TAMANHO_MAXIMO_DO_NOME_DO_ESPACO} caracteres."
            )
        object.__setattr__(self, "nome", limpo)

    def com_nome(self, nome: str) -> Espaco:
        return replace(self, nome=nome)

    def na_posicao(self, ordem: int) -> Espaco:
        return replace(self, ordem=ordem)

    def tem_o_nome(self, nome: str) -> bool:
        """Acento, maiúscula e espaço sobrando não contam."""
        return chave(self.nome) == chave(nome)


@dataclass(frozen=True)
class DivisaoEmEspacos:
    """Que espaço cuida de cada área."""

    espacos: Sequence[Espaco]
    areas: Mapping[str, EspacoId]
    """Pela chave da área. A que não está aqui é do espaço padrão."""

    @property
    def padrao(self) -> Espaco:
        return next(espaco for espaco in self.espacos if espaco.padrao)

    def da_area(self, area: str | None) -> EspacoId:
        return self.areas.get(chave(area), self.padrao.id)
