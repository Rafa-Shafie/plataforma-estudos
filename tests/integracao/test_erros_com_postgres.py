"""O caderno de erros de ponta a ponta no Postgres: eventos pelo outbox (ADR 0054)."""

from __future__ import annotations

from datetime import time

import pytest
from sqlalchemy.orm import Session, sessionmaker

from estudos.plataforma.api import criar_app
from estudos.plataforma.composicao import Aplicacao
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.aplicacao.tentativas import PedidoDeTentativa
from estudos.pratica.contratos.tentativa import Fonte, TipoDeErro
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.plataforma.api_em_memoria import cliente_local
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao


def test_confirmar_anular_e_confirmar_de_novo(fabrica: sessionmaker[Session]) -> None:
    aplicacao = Aplicacao(
        fabrica=fabrica,
        relogio=RelogioFixo(MEIO_DIA),
        ids=GeradorDeIdsSequencial(),
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
    )
    pwa = cliente_local(criar_app(aplicacao.transacao))
    conceito_id = pwa.post("/api/conceitos", json={"nome": "TCP"}).json()["id"]
    assert pwa.post(f"/api/conceitos/{conceito_id}/aprovar").status_code == 204
    with aplicacao.transacao() as casos:
        [registro] = casos.registrar_tentativas().executar(
            [
                PedidoDeTentativa(
                    fonte=Fonte.SIMULADO,
                    atividade="Simulado 1",
                    questao=4,
                    conceito_id=conceito_id,
                    acertou=False,
                    tipo_de_erro=TipoDeErro.INTERPRETACAO,
                )
            ]
        )
    tentativa_id = str(registro.tentativa.tentativa_id)
    confirmar = {"tentativa_ids": [tentativa_id]}

    def contadas() -> int:
        return int(pwa.get("/api/erros").json()["questoes"])

    assert contadas() == 0
    assert pwa.post("/api/tentativas/confirmar", json=confirmar).status_code == 204
    assert contadas() == 1
    assert pwa.post(f"/api/tentativas/{tentativa_id}/descartar").status_code == 204
    assert contadas() == 0
    assert pwa.post(f"/api/tentativas/{tentativa_id}/restaurar").status_code == 204
    assert pwa.post("/api/tentativas/confirmar", json=confirmar).status_code == 204
    # Lido duas vezes: reler a anulação antiga não apaga a confirmação nova.
    assert contadas() == 1
    assert contadas() == 1
