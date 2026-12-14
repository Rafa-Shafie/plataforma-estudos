"""A fila de aprendizado de ponta a ponta no Postgres: MCP registra, a PWA muda (ADR 0047)."""

from __future__ import annotations

from datetime import time
from typing import Any

import anyio
import pytest
from mcp import Client
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from estudos.plataforma.api import criar_app
from estudos.plataforma.composicao import Aplicacao
from estudos.plataforma.servidor_mcp import criar_servidor_mcp
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.plataforma.api_em_memoria import cliente_local
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao

ITEM = {
    "nome": "Webhooks",
    "area": "Integração de Sistemas",
    "prioridade": "alta",
    "origem": "projeto",
    "contexto": "Receber eventos sem perguntar toda hora.",
}


def test_registrar_pelo_mcp_e_mudar_pela_pwa(fabrica: sessionmaker[Session]) -> None:
    aplicacao = Aplicacao(
        fabrica=fabrica,
        relogio=RelogioFixo(MEIO_DIA),
        ids=GeradorDeIdsSequencial(),
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
    )

    async def registrar_duas_vezes() -> list[str]:
        desfechos = []
        async with Client(criar_servidor_mcp(aplicacao.transacao)) as cliente:
            for _ in range(2):
                resultado = await cliente.call_tool(
                    "registrar_na_fila_de_aprendizado", {"itens": [ITEM]}
                )
                assert not resultado.is_error, resultado.content
                assert resultado.structured_content is not None
                [registro] = resultado.structured_content["registros"]
                desfechos.append(registro["desfecho"])
        return desfechos

    assert anyio.run(registrar_duas_vezes) == ["criado", "ja_na_fila"]

    pwa = cliente_local(criar_app(aplicacao.transacao))
    [item] = pwa.get("/api/fila-de-aprendizado").json()
    mudanca = pwa.patch(
        f"/api/fila-de-aprendizado/{item['item_id']}", json={"andamento": "estudado"}
    )
    assert mudanca.status_code == 204
    [relido] = pwa.get("/api/fila-de-aprendizado").json()
    assert (relido["andamento"], relido["prioridade"]) == ("estudado", "alta")

    assert pwa.post(f"/api/fila-de-aprendizado/{item['item_id']}/descartar").status_code == 204

    async def registrar_o_descartado() -> str:
        async with Client(criar_servidor_mcp(aplicacao.transacao)) as cliente:
            resultado = await cliente.call_tool(
                "registrar_na_fila_de_aprendizado", {"itens": [ITEM]}
            )
            assert not resultado.is_error, resultado.content
            assert resultado.structured_content is not None
            [registro] = resultado.structured_content["registros"]
            return str(registro["desfecho"])

    assert anyio.run(registrar_o_descartado) == "descartado"

    def contar(tabela: str) -> Any:
        with fabrica() as sessao:
            return sessao.execute(text(f"select count(*) from {tabela}")).scalar_one()

    assert contar("conhecimento.item_da_fila") == 1
    assert contar("conhecimento.conceito") == 0
    assert contar("pratica.card") == 0
