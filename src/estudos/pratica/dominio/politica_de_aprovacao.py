"""A política de aprovação automática (ADR 0042): o que segura um card na fila.

Determinística e sem LLM. Ela confere forma, repetição e procedência; se o verso está certo,
ela não sabe. A marca de dúvida do assistente só serve para segurar, nunca para liberar.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from estudos.compartilhado.texto import chave, mais_parecido

VERSAO_DA_POLITICA = 1
"""Sobe quando uma conferência muda: fica gravada em cada card que entrou sozinho."""

SEMELHANCA_QUE_SEGURA_A_FRENTE = 0.8
SEMELHANCA_QUE_SEGURA_O_NOME = 0.75


@dataclass(frozen=True)
class PoliticaDeAprovacao:
    """Os interruptores do Rafael. De fábrica, desligados."""

    ligada: bool = False
    mudada_em: datetime | None = None
    conferencia: bool = False
    """O que entraria sozinho espera antes o parecer de um segundo modelo (ADR 0046)."""


def motivos_para_segurar(
    *,
    frente: str,
    verso: str,
    outras_frentes: Iterable[str],
    nome_parecido: str | None,
    duvidoso: bool,
) -> tuple[str, ...]:
    """Por que o card espera o Rafael. Vazio quer dizer que ele pode entrar."""
    motivos = []
    if duvidoso:
        motivos.append("O assistente marcou como duvidoso.")
    if chave(frente) == chave(verso):
        motivos.append("O verso é igual à frente.")
    parecida = mais_parecido(frente, outras_frentes, a_partir_de=SEMELHANCA_QUE_SEGURA_A_FRENTE)
    if parecida is not None:
        motivos.append(f"Frente muito parecida com outra deste conceito: “{parecida}”.")
    if nome_parecido is not None:
        motivos.append(f"Conceito novo com nome parecido com o de “{nome_parecido}”.")
    return tuple(motivos)
