"""Caso de uso: propor um conceito que um assistente pediu, sem criar cópia (ADR 0040).

O formulário do Rafael continua usando `ProporConceito`: o que ele escreve é criado.
"""

from __future__ import annotations

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    PropostaDeConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.busca import e_o_mesmo
from estudos.conhecimento.dominio.conceito import Conceito


class ProporConceitoSemRepetir:
    def __init__(self, *, conceitos: RepositorioDeConceitos, ids: GeradorDeIds) -> None:
        self._conceitos = conceitos
        self._ids = ids

    def executar(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> PropostaDeConceito:
        # Montado antes da procura: as regras de nome valem mesmo quando nada é criado.
        pedido = Conceito.propor(id=ConceitoId(self._ids.novo()), nome=nome, area=area, nivel=nivel)
        self._conceitos.travar_propostas()
        # Aprovado primeiro: é onde já estão o histórico e os cards do Rafael.
        for situacao in (SituacaoDeAprovacao.APROVADO, SituacaoDeAprovacao.PROPOSTO):
            for existente in self._conceitos.listar(situacao=situacao):
                if e_o_mesmo(existente, pedido):
                    return PropostaDeConceito(existente.id, existente.nome, reaproveitado=True)
        self._conceitos.salvar(pedido)
        return PropostaDeConceito(pedido.id, pedido.nome, reaproveitado=False)
