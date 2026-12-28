"""Confere a demonstração no ar, como o navegador de quem clonou (ADR 0067). Só a stdlib.

docker compose -f demonstracao.yml up --build --detach
python demonstracao/conferir.py
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Sequence

ESPERA_EM_SEGUNDOS = 180


def _pedir(url: str, *, cabecalhos: dict[str, str] | None = None) -> tuple[int, bytes]:
    pedido = urllib.request.Request(url, headers=cabecalhos or {})
    try:
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            return resposta.status, resposta.read()
    except urllib.error.HTTPError as erro:
        return erro.code, erro.read()


def _esperar_subir(base: str) -> None:
    fim = time.monotonic() + ESPERA_EM_SEGUNDOS
    while True:
        try:
            if _pedir(f"{base}/api/saude")[0] == 200:
                return
        except OSError:
            pass
        if time.monotonic() > fim:
            raise SystemExit("A demonstração não respondeu a tempo.")
        time.sleep(2)


def main(argumentos: Sequence[str]) -> int:
    base = argumentos[0] if argumentos else "http://127.0.0.1:8000"
    _esperar_subir(base)
    falhas: list[str] = []

    status, corpo = _pedir(f"{base}/")
    if status != 200 or b"<html" not in corpo.lower():
        falhas.append(f"a PWA não veio na raiz (status {status})")

    status, corpo = _pedir(f"{base}/api/sessao")
    if status != 200:
        falhas.append(f"a sessão de revisão não abriu (status {status})")
    else:
        sessao = json.loads(corpo)
        if not sessao["vencidos"] or not sessao["novos"]:
            falhas.append("não há card vencido e card novo para revisar")

    # O login continua valendo: um pedido que não é local segue recusado.
    status, _ = _pedir(f"{base}/api/sessao", cabecalhos={"Host": "outro.exemplo.com"})
    if status != 403:
        falhas.append(f"um endereço de fora não foi recusado (status {status})")

    for falha in falhas:
        print(f"FALHOU: {falha}", file=sys.stderr)
    if not falhas:
        print("Demonstração conferida: a PWA abre, há cards para revisar e o login segue valendo.")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
