"""Agendador com a biblioteca FSRS (ADR 0007 e ADR 0021).

Único lugar do sistema que conhece o FSRS. Traduz as quatro notas do Rafael para as notas
da biblioteca e guarda o estado dela como texto opaco e versionado dentro da agenda do card.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from fsrs import Card as CardDoFsrs
from fsrs import Rating, Scheduler, State
from fsrs.card import CardDict

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.compartilhado.instante import exigir_fuso
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda

# Identifica o formato dos `dados_do_algoritmo`. Mudou o formato, muda este valor, e o
# adaptador recusa o que não conhece em vez de agendar errado.
FORMATO_DOS_DADOS = "fsrs-6"

_NOTAS_DO_FSRS = {
    Nota.ERREI: Rating.Again,
    Nota.DIFICIL: Rating.Hard,
    Nota.BOM: Rating.Good,
    Nota.FACIL: Rating.Easy,
}

PASSOS_DE_APRENDIZADO_PADRAO = (timedelta(minutes=1), timedelta(minutes=10))
PASSOS_DE_REAPRENDIZADO_PADRAO = (timedelta(minutes=10),)
INTERVALO_MAXIMO_PADRAO_EM_DIAS = 36500


class DadosDoAgendadorInvalidos(ErroDeAplicacao):
    """A agenda guardada no card não está no formato que este agendador entende."""


class AgendadorFsrs:
    """Cumpre a porta `Agendador`.

    A retenção desejada é configuração do Rafael (a F3 passa a variar por importância),
    por isso não tem valor padrão aqui. A variação aleatória dos intervalos fica desligada
    por padrão, para a agenda ser previsível e testável.
    """

    def __init__(
        self,
        *,
        retencao_desejada: float,
        passos_de_aprendizado: tuple[timedelta, ...] = PASSOS_DE_APRENDIZADO_PADRAO,
        passos_de_reaprendizado: tuple[timedelta, ...] = PASSOS_DE_REAPRENDIZADO_PADRAO,
        intervalo_maximo_em_dias: int = INTERVALO_MAXIMO_PADRAO_EM_DIAS,
        com_variacao: bool = False,
    ) -> None:
        if not 0.0 < retencao_desejada < 1.0:
            raise ValueError("A retenção desejada fica entre 0 e 1 (ex.: 0,9 para 90%).")
        self._fsrs = Scheduler(
            desired_retention=retencao_desejada,
            learning_steps=passos_de_aprendizado,
            relearning_steps=passos_de_reaprendizado,
            maximum_interval=intervalo_maximo_em_dias,
            enable_fuzzing=com_variacao,
        )

    def agendar(
        self,
        estado: EstadoDeAgenda | None,
        nota: Nota,
        instante: datetime,
    ) -> EstadoDeAgenda:
        exigir_fuso(instante)
        momento = instante.astimezone(UTC)
        card = self._ler(estado, momento)

        novo_card, _registro = self._fsrs.review_card(
            card, _NOTAS_DO_FSRS[nota], review_datetime=momento
        )

        return EstadoDeAgenda(
            vence_em=novo_card.due,
            por_dia=novo_card.state == State.Review,
            dados_do_algoritmo=_gravar(novo_card),
        )

    def previa(
        self, estado: EstadoDeAgenda | None, instante: datetime
    ) -> Mapping[Nota, EstadoDeAgenda]:
        """A agenda de cada nota, sem gravar nada: a biblioteca devolve cartas novas."""
        return {nota: self.agendar(estado, nota, instante) for nota in Nota}

    @staticmethod
    def _ler(estado: EstadoDeAgenda | None, momento: datetime) -> CardDoFsrs:
        if estado is None:
            # `card_id` e `due` explícitos: a biblioteca olharia o relógio do sistema.
            return CardDoFsrs(card_id=0, due=momento)
        return _ler_dados(estado.dados_do_algoritmo)


def _gravar(card: CardDoFsrs) -> str:
    return json.dumps({"formato": FORMATO_DOS_DADOS, "card": card.to_dict()})


def _ler_dados(texto: str) -> CardDoFsrs:
    try:
        dados: Any = json.loads(texto)
        if not isinstance(dados, dict) or dados.get("formato") != FORMATO_DOS_DADOS:
            raise DadosDoAgendadorInvalidos(
                f"Formato de agenda desconhecido (esperado '{FORMATO_DOS_DADOS}')."
            )
        return CardDoFsrs.from_dict(cast(CardDict, dados["card"]))
    except (ValueError, KeyError, TypeError) as erro:
        raise DadosDoAgendadorInvalidos("Os dados da agenda do card estão corrompidos.") from erro
