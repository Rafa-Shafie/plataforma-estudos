"""O conteúdo de um card. Cada tipo de card tem o seu formato de conteúdo (ADR 0056).

Todo conteúdo tem `frente` e `verso`: é o que a conferência, a aprovação e a lista de repetidos
leem. Os tipos novos só acrescentam campos, que saem e entram como `detalhes`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Any, ClassVar, Self

from estudos.pratica.dominio.erros import ConteudoDeCardInvalido

MINIMO_DE_ALTERNATIVAS = 3
MAXIMO_DE_ALTERNATIVAS = 5


class TipoDeCard(StrEnum):
    """Lacuna e os tipos da F4 entram quando forem usados (ADR 0036)."""

    PERGUNTA_RESPOSTA = "pergunta_resposta"
    MULTIPLA_ESCOLHA = "multipla_escolha"
    TERMO = "termo"


def _texto_preenchido(texto: str, mensagem: str) -> None:
    if not texto.strip():
        raise ConteudoDeCardInvalido(mensagem)


@dataclass(frozen=True)
class PerguntaResposta:
    """Frente (a pergunta que o Rafael tenta recuperar) e verso (a resposta)."""

    tipo: ClassVar[TipoDeCard] = TipoDeCard.PERGUNTA_RESPOSTA

    frente: str
    verso: str

    def __post_init__(self) -> None:
        _texto_preenchido(self.frente, "A frente do card não pode ser vazia.")
        _texto_preenchido(self.verso, "O verso do card não pode ser vazio.")

    @property
    def detalhes(self) -> dict[str, Any]:
        return {}

    def com_textos(self, *, frente: str, verso: str) -> Self:
        return replace(self, frente=frente, verso=verso)


@dataclass(frozen=True)
class MultiplaEscolha:
    """Enunciado (`frente`), explicação da certa (`verso`) e de 3 a 5 alternativas.

    Só vale questão escrita pelo Rafael ou pela IA, nunca copiada de lista, simulado ou prova.
    """

    tipo: ClassVar[TipoDeCard] = TipoDeCard.MULTIPLA_ESCOLHA

    frente: str
    verso: str
    alternativas: tuple[str, ...]
    correta: int
    """A posição (a partir de 0) da alternativa certa em `alternativas`."""

    def __post_init__(self) -> None:
        _texto_preenchido(self.frente, "O enunciado não pode ser vazio.")
        _texto_preenchido(self.verso, "A explicação da resposta certa não pode ser vazia.")
        if not MINIMO_DE_ALTERNATIVAS <= len(self.alternativas) <= MAXIMO_DE_ALTERNATIVAS:
            raise ConteudoDeCardInvalido(
                f"Uma múltipla escolha tem de {MINIMO_DE_ALTERNATIVAS} a "
                f"{MAXIMO_DE_ALTERNATIVAS} alternativas."
            )
        for alternativa in self.alternativas:
            _texto_preenchido(alternativa, "Nenhuma alternativa pode ser vazia.")
        if len({_chave(a) for a in self.alternativas}) != len(self.alternativas):
            raise ConteudoDeCardInvalido("As alternativas não podem se repetir.")
        if not 0 <= self.correta < len(self.alternativas):
            raise ConteudoDeCardInvalido("A alternativa certa não está entre as alternativas.")

    @property
    def detalhes(self) -> dict[str, Any]:
        return {"alternativas": list(self.alternativas), "correta": self.correta}

    def com_textos(self, *, frente: str, verso: str) -> Self:
        return replace(self, frente=frente, verso=verso)


@dataclass(frozen=True)
class Termo:
    """Uma palavra de mecanismo (`frente`) em três camadas.

    O que é (`verso`), como funciona e onde aparece. O teste é explicar, nunca reconhecer.
    """

    tipo: ClassVar[TipoDeCard] = TipoDeCard.TERMO

    frente: str
    verso: str
    como_funciona: str
    onde_aparece: str

    def __post_init__(self) -> None:
        _texto_preenchido(self.frente, "O termo não pode ser vazio.")
        _texto_preenchido(self.verso, "A camada 'o que é' não pode ser vazia.")
        _texto_preenchido(self.como_funciona, "A camada 'como funciona' não pode ser vazia.")
        _texto_preenchido(self.onde_aparece, "A camada 'onde aparece' não pode ser vazia.")

    @property
    def detalhes(self) -> dict[str, Any]:
        return {"como_funciona": self.como_funciona, "onde_aparece": self.onde_aparece}

    def com_textos(self, *, frente: str, verso: str) -> Self:
        return replace(self, frente=frente, verso=verso)


ConteudoDoCard = PerguntaResposta | MultiplaEscolha | Termo


def montar_conteudo(
    tipo: str,
    *,
    frente: str,
    verso: str,
    detalhes: Mapping[str, Any] | None = None,
) -> ConteudoDoCard:
    """O único lugar que traduz os dados de fora (REST, MCP, banco) para o conteúdo do tipo.

    `detalhes` que o tipo não usa são ignorados: o banco e as telas podem mandar o que sobrar.
    """
    extras = detalhes or {}
    if tipo == TipoDeCard.PERGUNTA_RESPOSTA:
        return PerguntaResposta(frente=frente, verso=verso)
    if tipo == TipoDeCard.MULTIPLA_ESCOLHA:
        return MultiplaEscolha(
            frente=frente,
            verso=verso,
            alternativas=_alternativas(extras.get("alternativas")),
            correta=_posicao(extras.get("correta")),
        )
    if tipo == TipoDeCard.TERMO:
        return Termo(
            frente=frente,
            verso=verso,
            como_funciona=_texto(extras.get("como_funciona"), "como_funciona"),
            onde_aparece=_texto(extras.get("onde_aparece"), "onde_aparece"),
        )
    raise ConteudoDeCardInvalido(f"Tipo de card desconhecido: '{tipo}'.")


def corrigido(
    atual: ConteudoDoCard,
    *,
    frente: str,
    verso: str,
    detalhes: Mapping[str, Any] | None = None,
) -> ConteudoDoCard:
    """O mesmo tipo de card com texto novo. Sem `detalhes`, os campos extras ficam como estavam."""
    if detalhes is None:
        return atual.com_textos(frente=frente, verso=verso)
    return montar_conteudo(atual.tipo.value, frente=frente, verso=verso, detalhes=detalhes)


def _chave(texto: str) -> str:
    return " ".join(texto.split()).casefold()


def _texto(valor: object, nome: str) -> str:
    if not isinstance(valor, str):
        raise ConteudoDeCardInvalido(f"Falta '{nome}' no card.")
    return valor


def _alternativas(valor: object) -> tuple[str, ...]:
    if not isinstance(valor, (list, tuple)) or not all(isinstance(a, str) for a in valor):
        raise ConteudoDeCardInvalido("Faltam as alternativas do card (uma lista de textos).")
    return tuple(a.strip() for a in valor)


def _posicao(valor: object) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ConteudoDeCardInvalido("Falta a posição da alternativa certa.")
    return valor
