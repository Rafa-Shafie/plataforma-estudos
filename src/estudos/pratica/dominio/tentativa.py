"""A tentativa: o resultado de uma questão de fixação, lista, simulado ou prova (ADR 0054).

Nunca guarda o enunciado. O assistente registra; só conta depois que o Rafael confirma.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from estudos.compartilhado.instante import exigir_fuso
from estudos.compartilhado.texto import chave, tem_dado_pessoal
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import TentativaAnulada, TentativaConfirmada
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro
from estudos.pratica.dominio.erros import DadoPessoalNaTentativa, TentativaInvalida

TAMANHO_MAXIMO_DA_ATIVIDADE = 120
MAIOR_NUMERO_DE_QUESTAO = 999


class SituacaoDaTentativa(StrEnum):
    PROPOSTA = "proposta"
    CONFIRMADA = "confirmada"
    DESCARTADA = "descartada"


@dataclass(frozen=True)
class Questao:
    """Qual questão foi, sem o texto dela."""

    fonte: Fonte
    atividade: str
    numero: int
    feita_em: date

    def __post_init__(self) -> None:
        atividade = self.atividade.strip()
        if not atividade:
            raise TentativaInvalida("Diga o nome da lista, do simulado ou da prova.")
        if len(atividade) > TAMANHO_MAXIMO_DA_ATIVIDADE:
            raise TentativaInvalida(
                f"O nome da atividade passa de {TAMANHO_MAXIMO_DA_ATIVIDADE} caracteres."
            )
        if tem_dado_pessoal(atividade):
            raise DadoPessoalNaTentativa(
                "O caderno não guarda dado pessoal: tire o e-mail ou o número longo do nome."
            )
        if not 1 <= self.numero <= MAIOR_NUMERO_DE_QUESTAO:
            raise TentativaInvalida(f"O número da questão vai de 1 a {MAIOR_NUMERO_DE_QUESTAO}.")
        object.__setattr__(self, "atividade", atividade)

    def e_a_mesma(self, outra: Questao) -> bool:
        return (
            self.fonte is outra.fonte
            and chave(self.atividade) == chave(outra.atividade)
            and self.numero == outra.numero
            and self.feita_em == outra.feita_em
        )


class Tentativa:
    def __init__(
        self,
        *,
        id: TentativaId,
        questao: Questao,
        conceito_id: ConceitoId,
        acertou: bool,
        registrada_em: datetime,
        tipo_de_erro: TipoDeErro | None = None,
        confianca: Confianca | None = None,
        confirmada_em: datetime | None = None,
        descartada_em: datetime | None = None,
    ) -> None:
        _exigir_tipo_so_no_erro(acertou, tipo_de_erro)
        self._id = id
        self._questao = questao
        self._conceito_id = conceito_id
        self._acertou = acertou
        self._tipo_de_erro = tipo_de_erro
        self._confianca = confianca
        self._registrada_em = exigir_fuso(registrada_em)
        self._confirmada_em = None if confirmada_em is None else exigir_fuso(confirmada_em)
        self._descartada_em = None if descartada_em is None else exigir_fuso(descartada_em)

    @property
    def id(self) -> TentativaId:
        return self._id

    @property
    def questao(self) -> Questao:
        return self._questao

    @property
    def conceito_id(self) -> ConceitoId:
        return self._conceito_id

    @property
    def acertou(self) -> bool:
        return self._acertou

    @property
    def tipo_de_erro(self) -> TipoDeErro | None:
        return self._tipo_de_erro

    @property
    def confianca(self) -> Confianca | None:
        return self._confianca

    @property
    def registrada_em(self) -> datetime:
        return self._registrada_em

    @property
    def confirmada_em(self) -> datetime | None:
        return self._confirmada_em

    @property
    def descartada_em(self) -> datetime | None:
        return self._descartada_em

    @property
    def situacao(self) -> SituacaoDaTentativa:
        if self._descartada_em is not None:
            return SituacaoDaTentativa.DESCARTADA
        if self._confirmada_em is not None:
            return SituacaoDaTentativa.CONFIRMADA
        return SituacaoDaTentativa.PROPOSTA

    def corrigir(
        self, *, conceito_id: ConceitoId, acertou: bool, tipo_de_erro: TipoDeErro | None
    ) -> None:
        """Só enquanto proposta: depois de confirmada, o que contou não muda por baixo."""
        if self.situacao is not SituacaoDaTentativa.PROPOSTA:
            raise TentativaInvalida(
                "Só dá para corrigir o que ainda espera confirmação. "
                "Descarte e restaure para corrigir."
            )
        _exigir_tipo_so_no_erro(acertou, tipo_de_erro)
        self._conceito_id = conceito_id
        self._acertou = acertou
        self._tipo_de_erro = tipo_de_erro

    def confirmar(self, agora: datetime) -> TentativaConfirmada | None:
        """Passa a contar. Confirmar de novo não publica nada."""
        if self.situacao is SituacaoDaTentativa.DESCARTADA:
            raise TentativaInvalida("Essa tentativa foi descartada: restaure antes de confirmar.")
        if self._confirmada_em is not None:
            return None
        self._confirmada_em = exigir_fuso(agora)
        return TentativaConfirmada(
            ocorreu_em=self._confirmada_em,
            tentativa_id=self._id,
            conceito_id=self._conceito_id,
            fonte=self._questao.fonte,
            acertou=self._acertou,
            tipo_de_erro=self._tipo_de_erro,
            confianca=self._confianca,
            feita_em=self._questao.feita_em,
        )

    def descartar(self, agora: datetime) -> TentativaAnulada | None:
        """Sai da lista e fica guardada. A que já contava deixa de contar."""
        if self._descartada_em is not None:
            return None
        self._descartada_em = exigir_fuso(agora)
        if self._confirmada_em is None:
            return None
        return TentativaAnulada(
            ocorreu_em=self._descartada_em,
            tentativa_id=self._id,
            conceito_id=self._conceito_id,
        )

    def restaurar(self) -> None:
        """Volta a esperar confirmação."""
        if self._descartada_em is not None:
            self._descartada_em = None
            self._confirmada_em = None


def achar_repetida(questao: Questao, tentativas: Iterable[Tentativa]) -> Tentativa | None:
    return next((t for t in tentativas if t.questao.e_a_mesma(questao)), None)


def _exigir_tipo_so_no_erro(acertou: bool, tipo_de_erro: TipoDeErro | None) -> None:
    if acertou and tipo_de_erro is not None:
        raise TentativaInvalida("Questão certa não tem tipo de erro.")
