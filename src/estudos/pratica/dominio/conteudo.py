"""O conteúdo de um card. Cada tipo de card tem o seu formato de conteúdo."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar

from estudos.pratica.dominio.erros import ConteudoDeCardInvalido


class TipoDeCard(StrEnum):
    """Hoje só existe pergunta e resposta. Lacuna e múltipla escolha entram quando forem usadas."""

    PERGUNTA_RESPOSTA = "pergunta_resposta"


@dataclass(frozen=True)
class PerguntaResposta:
    """Frente (a pergunta que o Rafael tenta recuperar) e verso (a resposta)."""

    tipo: ClassVar[TipoDeCard] = TipoDeCard.PERGUNTA_RESPOSTA

    frente: str
    verso: str

    def __post_init__(self) -> None:
        if not self.frente.strip():
            raise ConteudoDeCardInvalido("A frente do card não pode ser vazia.")
        if not self.verso.strip():
            raise ConteudoDeCardInvalido("O verso do card não pode ser vazio.")


# Quando surgir outro tipo, vira uma união: ConteudoDoCard = PerguntaResposta | Lacuna.
# O adaptador de persistência guarda `tipo` ao lado do conteúdo, então o card não muda.
ConteudoDoCard = PerguntaResposta
