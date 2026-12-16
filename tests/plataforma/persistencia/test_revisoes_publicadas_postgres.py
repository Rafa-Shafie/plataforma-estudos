"""A leitura das revisões no outbox, inclusive as gravadas no formato antigo (ADR 0038)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import UUID

import pytest
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.plataforma.persistencia.outbox import OutboxRegistro, PublicadorNoOutbox
from estudos.plataforma.persistencia.revisoes_publicadas import RevisoesPublicadasNoOutbox
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoDesfeita, RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 2, 15, 0, tzinfo=UTC)


def _evento(confianca: Confianca | None) -> RevisaoRegistrada:
    return RevisaoRegistrada(
        ocorreu_em=AGORA,
        card_id=CardId(UUID(int=1)),
        conceito_id=ConceitoId(UUID(int=99)),
        nota=Nota.BOM,
        dia_de_estudo=date(2026, 12, 2),
        era_nova=True,
        confianca=confianca,
    )


def test_le_o_que_foi_publicado_a_partir_de_uma_posicao(sessao: Session) -> None:
    PublicadorNoOutbox(sessao).publicar([_evento(None), _evento(Confianca.SEGURO)])
    leitor = RevisoesPublicadasNoOutbox(sessao)

    primeira, segunda = leitor.a_partir_de(0)

    assert primeira.evento == _evento(None)
    assert segunda.evento == _evento(Confianca.SEGURO)
    assert [r.posicao for r in leitor.a_partir_de(primeira.posicao)] == [segunda.posicao]


def test_o_formato_antigo_vem_sem_confianca_e_outros_eventos_ficam_de_fora(
    sessao: Session,
) -> None:
    antigo = {
        "ocorreu_em": AGORA.isoformat(),
        "card_id": str(UUID(int=1)),
        "conceito_id": str(UUID(int=99)),
        "nota": "bom",
        "dia_de_estudo": "2026-12-02",
        "era_nova": True,
    }
    for tipo in ("pratica.revisao_registrada.v1", "outro.evento.v1"):
        sessao.add(OutboxRegistro(tipo=tipo, ocorreu_em=AGORA, dados=antigo, publicado_em=None))
    sessao.flush()

    [lida] = RevisoesPublicadasNoOutbox(sessao).a_partir_de(0)

    assert lida.evento == _evento(None)


def test_le_a_revisao_com_o_id_e_a_desfeita_na_ordem(sessao: Session) -> None:
    revisao_id = RevisaoId(UUID(int=7))
    registrada = replace(_evento(Confianca.SEGURO), revisao_id=revisao_id)
    desfeita = RevisaoDesfeita(
        ocorreu_em=AGORA,
        revisao_id=revisao_id,
        card_id=registrada.card_id,
        conceito_id=registrada.conceito_id,
    )
    PublicadorNoOutbox(sessao).publicar([registrada, desfeita])

    primeira, segunda = RevisoesPublicadasNoOutbox(sessao).a_partir_de(0)

    assert primeira.evento == registrada
    assert segunda.evento == desfeita
