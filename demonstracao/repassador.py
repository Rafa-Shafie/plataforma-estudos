"""Só da demonstração (ADR 0067): leva ao servidor o que chega pela porta publicada.

Dentro do contêiner o servidor continua ouvindo só em `127.0.0.1`, como no notebook, e o login
não muda. Quem limita o acesso é o Compose, que publica a porta só no computador de quem roda.
"""

from __future__ import annotations

import asyncio

_PEDACO = 65536


async def _copiar(origem: asyncio.StreamReader, destino: asyncio.StreamWriter) -> None:
    try:
        while dados := await origem.read(_PEDACO):
            destino.write(dados)
            await destino.drain()
        destino.write_eof()
    except OSError:
        destino.close()


async def abrir(*, ouvir_em: str, porta: int, porta_do_servidor: int) -> asyncio.Server:
    """Começa a ouvir e devolve o servidor de repasse, que quem chama fecha."""

    async def ligar(leitor: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
        try:
            do_servidor, para_o_servidor = await asyncio.open_connection(
                "127.0.0.1", porta_do_servidor
            )
        except OSError:
            escritor.close()
            return
        try:
            await asyncio.gather(_copiar(leitor, para_o_servidor), _copiar(do_servidor, escritor))
        finally:
            para_o_servidor.close()
            escritor.close()

    return await asyncio.start_server(ligar, ouvir_em, porta)


async def repassar(*, ouvir_em: str, porta: int, porta_do_servidor: int) -> None:
    servidor = await abrir(ouvir_em=ouvir_em, porta=porta, porta_do_servidor=porta_do_servidor)
    async with servidor:
        await servidor.serve_forever()
