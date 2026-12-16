"""As regras do Progresso (ADR 0049): o que é acerto, o que conta e em que faixa cai."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota

MINIMO_DE_RESPOSTAS = 5
"""Com menos que isso, uma porcentagem engana mais do que informa."""
PERCENTUAL_PARA_BEM = 85
PERCENTUAL_PARA_MAIS_OU_MENOS = 60


class Faixa(StrEnum):
    MAL = "mal"
    MAIS_OU_MENOS = "mais_ou_menos"
    BEM = "bem"
    DADOS_INSUFICIENTES = "dados_insuficientes"


class Recorte(StrEnum):
    """O período mostrado. A semana vai de segunda a domingo."""

    HOJE = "hoje"
    SEMANA = "semana"
    MES = "mes"
    ANO = "ano"
    TUDO = "tudo"


@dataclass(frozen=True)
class Resposta:
    """Uma revisão como Avaliação a guarda. `posicao` é a ordem em que ela foi publicada."""

    posicao: int
    card_id: CardId
    conceito_id: ConceitoId
    nota: Nota
    confianca: Confianca | None
    dia_de_estudo: date
    era_nova: bool
    respondida_em: datetime
    revisao_id: RevisaoId | None = None

    @property
    def acertou(self) -> bool:
        return self.nota is not Nota.ERREI


@dataclass(frozen=True)
class Aproveitamento:
    acertos: int
    respostas: int

    @property
    def percentual(self) -> int | None:
        """Arredondado para baixo, para o número nunca passar de faixa sozinho."""
        return None if self.respostas == 0 else self.acertos * 100 // self.respostas

    @property
    def faixa(self) -> Faixa:
        percentual = self.percentual
        if percentual is None or self.respostas < MINIMO_DE_RESPOSTAS:
            return Faixa.DADOS_INSUFICIENTES
        if percentual >= PERCENTUAL_PARA_BEM:
            return Faixa.BEM
        if percentual >= PERCENTUAL_PARA_MAIS_OU_MENOS:
            return Faixa.MAIS_OU_MENOS
        return Faixa.MAL


@dataclass(frozen=True)
class Volume:
    respostas: int
    cards: int
    """Cards diferentes."""
    novos: int
    """Cards vistos pela primeira vez."""


def aproveitamento(respostas: Sequence[Resposta]) -> Aproveitamento:
    return Aproveitamento(
        acertos=sum(resposta.acertou for resposta in respostas), respostas=len(respostas)
    )


def volume(respostas: Iterable[Resposta]) -> Volume:
    todas = tuple(respostas)
    return Volume(
        respostas=len(todas),
        cards=len({resposta.card_id for resposta in todas}),
        novos=len({resposta.card_id for resposta in todas if resposta.era_nova}),
    )


def primeiras_do_dia(respostas: Iterable[Resposta]) -> list[Resposta]:
    """A primeira resposta de cada card em cada dia de estudo, na ordem em que foram dadas."""
    primeiras: dict[tuple[CardId, date], Resposta] = {}
    for resposta in sorted(respostas, key=lambda r: (r.respondida_em, r.posicao)):
        primeiras.setdefault((resposta.card_id, resposta.dia_de_estudo), resposta)
    return list(primeiras.values())


def inicio_do_recorte(recorte: Recorte, hoje: date) -> date | None:
    """O primeiro dia do recorte que termina hoje; nada para "tudo"."""
    match recorte:
        case Recorte.HOJE:
            return hoje
        case Recorte.SEMANA:
            return hoje - timedelta(days=hoje.weekday())
        case Recorte.MES:
            return hoje.replace(day=1)
        case Recorte.ANO:
            return hoje.replace(month=1, day=1)
        case Recorte.TUDO:
            return None


def ano_da_retrospectiva(hoje: date) -> int | None:
    """O ano que a retrospectiva mostra, de 15 de dezembro a 15 de janeiro; fora disso, nenhum."""
    if hoje.month == 12 and hoje.day >= 15:
        return hoje.year
    if hoje.month == 1 and hoje.day <= 15:
        return hoje.year - 1
    return None
