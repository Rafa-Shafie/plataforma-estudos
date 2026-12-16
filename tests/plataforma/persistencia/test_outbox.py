"""Serialização dos eventos para o outbox (sem banco)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.plataforma.persistencia.outbox import serializar_evento
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota


def test_o_evento_vira_tipo_mais_dados_prontos_para_json() -> None:
    evento = RevisaoRegistrada(
        ocorreu_em=datetime(2026, 12, 2, 15, 0, tzinfo=UTC),
        card_id=CardId(UUID(int=1)),
        conceito_id=ConceitoId(UUID(int=2)),
        nota=Nota.BOM,
        dia_de_estudo=date(2026, 12, 2),
        era_nova=True,
        confianca=Confianca.SEGURO,
        revisao_id=RevisaoId(UUID(int=3)),
    )

    tipo, dados = serializar_evento(evento)

    assert tipo == "pratica.revisao_registrada.v3"
    assert dados == {
        "ocorreu_em": "2026-12-02T15:00:00+00:00",
        "card_id": "00000000-0000-0000-0000-000000000001",
        "conceito_id": "00000000-0000-0000-0000-000000000002",
        "nota": "bom",
        "dia_de_estudo": "2026-12-02",
        "era_nova": True,
        "confianca": "seguro",
        "revisao_id": "00000000-0000-0000-0000-000000000003",
    }
    assert json.loads(json.dumps(dados)) == dados
