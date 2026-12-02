"""Implementação, em Conhecimento, da consulta que os outros contextos usam."""

from __future__ import annotations

from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao


class ConsultaDeConceitosPeloRepositorio:
    """Cumpre `ConsultaDeConceitos` (contratos) lendo o repositório do próprio contexto."""

    def __init__(self, *, conceitos: RepositorioDeConceitos) -> None:
        self._conceitos = conceitos

    def situacao_do(self, conceito_id: ConceitoId) -> SituacaoDeAprovacao | None:
        conceito = self._conceitos.obter(conceito_id)
        return None if conceito is None else conceito.situacao
