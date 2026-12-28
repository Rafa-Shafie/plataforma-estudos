"""As travas da demonstração que não precisam de banco (ADR 0067)."""

from __future__ import annotations

import asyncio

from demonstracao.iniciar import e_o_banco_da_demonstracao
from demonstracao.repassador import abrir


def test_so_liga_com_o_banco_descartavel_do_compose() -> None:
    assert e_o_banco_da_demonstracao("postgresql+psycopg://demo:demo@banco-demo:5432/demo")
    assert not e_o_banco_da_demonstracao("postgresql+psycopg://a:b@127.0.0.1:5432/estudos")
    assert not e_o_banco_da_demonstracao("postgresql+psycopg://a:b@banco.exemplo.com/estudos")


def test_o_repassador_leva_o_pedido_ao_servidor_local_e_traz_a_resposta() -> None:
    async def conversar() -> tuple[bytes, str]:
        de_onde: list[str] = []

        async def ecoar(leitor: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
            de_onde.append(escritor.get_extra_info("peername")[0])
            escritor.write(await leitor.read())
            await escritor.drain()
            escritor.close()

        servidor = await asyncio.start_server(ecoar, "127.0.0.1", 0)
        porta_do_servidor = servidor.sockets[0].getsockname()[1]
        repasse = await abrir(ouvir_em="127.0.0.1", porta=0, porta_do_servidor=porta_do_servidor)
        async with servidor, repasse:
            leitor, escritor = await asyncio.open_connection(
                "127.0.0.1", repasse.sockets[0].getsockname()[1]
            )
            escritor.write(b"GET /api/saude")
            escritor.write_eof()
            resposta = await asyncio.wait_for(leitor.read(), timeout=5)
            escritor.close()
        return resposta, de_onde[0]

    resposta, de_onde = asyncio.run(conversar())

    assert resposta == b"GET /api/saude"
    # O servidor vê um pedido do próprio computador: o login não precisa mudar.
    assert de_onde == "127.0.0.1"
