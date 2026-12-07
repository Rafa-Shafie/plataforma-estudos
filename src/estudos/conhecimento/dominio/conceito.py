"""Agregado Conceito: a unidade fina de conhecimento (ADR 0011)."""

from __future__ import annotations

from typing import Self

from estudos.compartilhado.raiz_de_agregado import RaizDeAgregado
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.erros import (
    NomeDeConceitoInvalido,
    TransicaoDeConceitoInvalida,
)

TAMANHO_MAXIMO_DO_NOME = 200


class Conceito(RaizDeAgregado):
    """Conceito fino (ex.: "rotação em AVL"), agrupado numa área.

    Nasce proposto. Só o Rafael o aprova; um conceito aprovado nunca é descartado
    nem apagado (ADR 0011). Os estados ativo, manutenção e dormente chegam na F3.
    """

    def __init__(
        self,
        *,
        id: ConceitoId,
        nome: str,
        area: str | None,
        situacao: SituacaoDeAprovacao,
        nivel: NivelDoConceito | None = None,
    ) -> None:
        super().__init__()
        self._id = id
        self._nome = _validar_nome(nome)
        self._area = _normalizar_area(area)
        self._situacao = situacao
        self._nivel = nivel

    @classmethod
    def propor(
        cls,
        *,
        id: ConceitoId,
        nome: str,
        area: str | None = None,
        nivel: NivelDoConceito | None = None,
    ) -> Self:
        return cls(id=id, nome=nome, area=area, nivel=nivel, situacao=SituacaoDeAprovacao.PROPOSTO)

    @property
    def id(self) -> ConceitoId:
        return self._id

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def area(self) -> str | None:
        return self._area

    @property
    def situacao(self) -> SituacaoDeAprovacao:
        return self._situacao

    @property
    def nivel(self) -> NivelDoConceito | None:
        return self._nivel

    def aprovar(self) -> None:
        self._exigir_proposto("aprovado")
        self._situacao = SituacaoDeAprovacao.APROVADO

    def descartar(self) -> None:
        self._exigir_proposto("descartado")
        self._situacao = SituacaoDeAprovacao.DESCARTADO

    def editar(self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None) -> None:
        """O Rafael corrige a proposta antes de aprovar. Depois de aprovado, não muda (ADR 0024).

        Substitui os três campos: quem não manda a área ou o nível deixa o conceito sem eles.
        """
        self._exigir_proposto("editado")
        self._nome = _validar_nome(nome)
        self._area = _normalizar_area(area)
        self._nivel = nivel

    def _exigir_proposto(self, destino: str) -> None:
        if self._situacao is not SituacaoDeAprovacao.PROPOSTO:
            raise TransicaoDeConceitoInvalida(
                f"Só um conceito proposto pode ser {destino} "
                f"(situação atual: {self._situacao.value})."
            )


def _validar_nome(nome: str) -> str:
    limpo = nome.strip()
    if not limpo:
        raise NomeDeConceitoInvalido("O nome do conceito não pode ser vazio.")
    if len(limpo) > TAMANHO_MAXIMO_DO_NOME:
        raise NomeDeConceitoInvalido(
            f"O nome do conceito passa de {TAMANHO_MAXIMO_DO_NOME} caracteres."
        )
    return limpo


def _normalizar_area(area: str | None) -> str | None:
    if area is None:
        return None
    limpa = area.strip()
    return limpa or None
