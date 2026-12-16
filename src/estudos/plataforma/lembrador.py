"""A rodada do lembrete (ADR 0055): pede ao servidor local que mande o aviso, se for a hora.

Quem decide tudo (a hora, o que há para revisar, uma vez por dia) é o servidor. Este programa
só o chama, de hora em hora, pela tarefa agendada.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Any

from estudos.plataforma.conferidor import API_LOCAL

ESPERA_PELA_API_EM_SEGUNDOS = 90
_CAMINHO = "/api/lembrete/enviar"


class LembreteFalhou(RuntimeError):
    """A rodada não terminou. A próxima tenta de novo."""


def pedir_o_envio(base: str = API_LOCAL) -> Mapping[str, Any]:
    pedido = urllib.request.Request(f"{base.rstrip('/')}{_CAMINHO}", data=b"", method="POST")
    # Sem proxy: o pedido não pode sair do computador.
    abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with abridor.open(pedido, timeout=ESPERA_PELA_API_EM_SEGUNDOS) as resposta:
            rodada: Mapping[str, Any] = json.load(resposta)
    except urllib.error.HTTPError as erro:
        raise LembreteFalhou(f"O servidor respondeu {erro.code}.") from erro
    except (urllib.error.URLError, TimeoutError, ValueError) as erro:
        raise LembreteFalhou("Não consegui falar com o servidor local.") from erro
    return rodada
