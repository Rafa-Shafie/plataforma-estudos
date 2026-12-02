"""A agenda de um card: quando ele vence. O resto é segredo do algoritmo (ADR 0007)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from estudos.compartilhado.instante import exigir_fuso


@dataclass(frozen=True)
class EstadoDeAgenda:
    """Resultado de agendar um card.

    `dados_do_algoritmo` é opaco para o domínio: só o adaptador do agendador sabe lê-lo.
    Ele deve levar uma versão de formato, para o algoritmo poder ser trocado (ADR 0007).
    """

    vence_em: datetime
    dados_do_algoritmo: str

    def __post_init__(self) -> None:
        exigir_fuso(self.vence_em)
