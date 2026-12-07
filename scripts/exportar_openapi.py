"""Grava os contratos das duas portas de entrada em `docs/api/` (ADR 0017, 0023 e 0027).

`openapi.json` é a API REST (o front gera os tipos TypeScript a partir dele) e `mcp.json` são
as ferramentas que o ChatGPT e o Claude enxergam. Um teste falha se o código mudar e o arquivo
não, então rode isto quando mudar uma rota, uma ferramenta ou um formato de resposta:

    uv run python scripts/exportar_openapi.py
"""

from __future__ import annotations

from pathlib import Path

from estudos.plataforma.api import esquema_openapi_em_texto
from estudos.plataforma.servidor_mcp import esquema_mcp_em_texto

PASTA = Path(__file__).resolve().parents[1] / "docs" / "api"


def main() -> int:
    PASTA.mkdir(parents=True, exist_ok=True)
    esquemas = {"openapi.json": esquema_openapi_em_texto(), "mcp.json": esquema_mcp_em_texto()}
    for nome, texto in esquemas.items():
        # newline="\n": o arquivo é igual em qualquer sistema (o teste compara o texto).
        with (PASTA / nome).open("w", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(texto)
        print(f"Esquema gravado em {PASTA / nome}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
