"""Traz para o modelo de leitura de Avaliação o que Prática publicou desde a última vez."""

from __future__ import annotations

from estudos.avaliacao.aplicacao.portas import (
    RepositorioDeRespostas,
    RevisaoPublicada,
    RevisoesPublicadas,
)
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.pratica.contratos.eventos import RevisaoDesfeita, RevisaoRegistrada

FOLGA_DE_LEITURA = 100
"""Quantas posições reler: uma transação lenta pode confirmar depois de uma posição maior."""


class AtualizarRespostas:
    def __init__(
        self, *, publicadas: RevisoesPublicadas, respostas: RepositorioDeRespostas
    ) -> None:
        self._publicadas = publicadas
        self._respostas = respostas

    def executar(self) -> None:
        desde = max(0, self._respostas.ultima_posicao() - FOLGA_DE_LEITURA)
        publicadas = self._publicadas.a_partir_de(desde)
        # Primeiro as respostas, depois as anulações: uma anulação sempre vem de uma resposta
        # anterior, que pode ter chegado neste mesmo lote.
        self._respostas.registrar(
            [_resposta(p, p.evento) for p in publicadas if isinstance(p.evento, RevisaoRegistrada)]
        )
        for publicada in publicadas:
            if isinstance(publicada.evento, RevisaoDesfeita):
                self._respostas.anular(
                    [publicada.evento.revisao_id], em=publicada.evento.ocorreu_em
                )


def _resposta(publicada: RevisaoPublicada, evento: RevisaoRegistrada) -> Resposta:
    return Resposta(
        posicao=publicada.posicao,
        card_id=evento.card_id,
        conceito_id=evento.conceito_id,
        nota=evento.nota,
        confianca=evento.confianca,
        dia_de_estudo=evento.dia_de_estudo,
        era_nova=evento.era_nova,
        respondida_em=evento.ocorreu_em,
        revisao_id=evento.revisao_id,
    )
