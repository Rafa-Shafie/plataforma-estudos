"""Grava o esquema OpenAPI da API em `docs/api/openapi.json` (ADR 0017 e ADR 0023).

O front gera os tipos TypeScript a partir deste arquivo. Um teste falha se a API mudar e o
arquivo não, então rode isto quando mudar uma rota ou um formato de resposta:

    uv run python scripts/exportar_openapi.py
"""

from __future__ import annotations

from pathlib import Path

from estudos.plataforma.api import esquema_openapi_em_texto

DESTINO = Path(__file__).resolve().parents[1] / "docs" / "api" / "openapi.json"


def main() -> int:
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n": o arquivo é igual em qualquer sistema (o teste compara o texto).
    with DESTINO.open("w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write(esquema_openapi_em_texto())
    print(f"Esquema gravado em {DESTINO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
