"""Implementação, em Conhecimento, dos comandos que os outros contextos usam (ADR 0025)."""

from __future__ import annotations

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import (
    AprovarConceito,
    DescartarConceito,
)
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.conhecimento.aplicacao.propor_conceito_sem_repetir import ProporConceitoSemRepetir
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    PropostaDeConceito,
)


class ComandosDeConceitosPelosCasosDeUso:
    """Cumpre `ComandosDeConceitos` (contratos) com os casos de uso do próprio contexto.

    Assim as regras de Conhecimento valem igual, venha o pedido da rota ou de outro contexto.
    """

    def __init__(self, *, conceitos: RepositorioDeConceitos, ids: GeradorDeIds) -> None:
        self._conceitos = conceitos
        self._ids = ids

    def propor(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> ConceitoId:
        return ProporConceito(conceitos=self._conceitos, ids=self._ids).executar(
            nome=nome, area=area, nivel=nivel
        )

    def propor_sem_repetir(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> PropostaDeConceito:
        return ProporConceitoSemRepetir(conceitos=self._conceitos, ids=self._ids).executar(
            nome=nome, area=area, nivel=nivel
        )

    def aprovar(self, conceito_id: ConceitoId) -> None:
        AprovarConceito(conceitos=self._conceitos).executar(conceito_id=conceito_id)

    def descartar(self, conceito_id: ConceitoId) -> None:
        DescartarConceito(conceitos=self._conceitos).executar(conceito_id=conceito_id)
