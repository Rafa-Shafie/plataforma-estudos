"""Hook PreToolUse do Claude Code: pede confirmação do Rafael antes de mexer nas travas.

As travas são os arquivos que garantem a arquitetura (ADR 0004). Se o agente
pudesse editá-las livremente, poderia afrouxar a própria fiscalização. Este hook
não bloqueia: devolve "ask", e o Claude Code pergunta ao Rafael antes de seguir.

Lê o evento em JSON na entrada padrão. Só usa stdlib (roda com qualquer Python 3.11+).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

# Caminhos relativos à raiz do projeto, sempre com "/".
TRAVAS_ARQUIVO = (".importlinter", ".claude/settings.json")
TRAVAS_PASTA = (".github/", "docs/adr/", "scripts/hooks/")

FERRAMENTAS_DE_ARQUIVO = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
FERRAMENTAS_DE_SHELL = {"Bash", "PowerShell"}

# Trechos que, num comando de shell, indicam que uma trava pode ser tocada.
TRECHOS_EM_COMANDO = (
    ".importlinter",
    ".github",
    "docs/adr",
    "docs\\adr",
    ".claude/settings",
    ".claude\\settings",
    "scripts/hooks",
    "scripts\\hooks",
)


def _relativo(caminho: str, raiz: str) -> str:
    """Normaliza para caminho relativo à raiz, com "/" e minúsculas no Windows."""
    normal = PureWindowsPath(caminho).as_posix() if "\\" in caminho else caminho
    raiz_normal = PureWindowsPath(raiz).as_posix() if "\\" in raiz else raiz
    alvo = PurePosixPath(normal)
    base = PurePosixPath(raiz_normal)
    if alvo.is_absolute() or (len(normal) > 1 and normal[1] == ":"):
        texto, prefixo = str(alvo).lower(), str(base).lower().rstrip("/") + "/"
        if texto.startswith(prefixo):
            return str(alvo)[len(prefixo) :]
        return str(alvo)
    return str(alvo).removeprefix("./")


def _caminho_e_trava(relativo: str) -> bool:
    rel = relativo.lower()
    return rel in TRAVAS_ARQUIVO or any(rel.startswith(pasta) for pasta in TRAVAS_PASTA)


def decidir(evento: dict[str, Any], raiz: str) -> str | None:
    """Devolve o motivo para pedir confirmação, ou None se a ação está liberada."""
    ferramenta = evento.get("tool_name", "")
    entrada = evento.get("tool_input") or {}
    if ferramenta in FERRAMENTAS_DE_ARQUIVO:
        caminho = entrada.get("file_path") or entrada.get("notebook_path") or ""
        if caminho and _caminho_e_trava(_relativo(str(caminho), raiz)):
            return f"'{caminho}' é uma trava da arquitetura (ADR 0004)."
    elif ferramenta in FERRAMENTAS_DE_SHELL:
        comando = str(entrada.get("command", ""))
        tocados = [trecho for trecho in TRECHOS_EM_COMANDO if trecho in comando]
        if tocados:
            return f"O comando menciona trava da arquitetura ({', '.join(tocados)}; ADR 0004)."
    return None


def main() -> int:
    try:
        evento = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 0
    if not isinstance(evento, dict):
        return 0
    raiz = os.environ.get("CLAUDE_PROJECT_DIR") or str(evento.get("cwd") or os.getcwd())
    motivo = decidir(evento, raiz)
    if motivo is None:
        return 0
    resposta = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"{motivo} Exige confirmação do Rafael.",
        }
    }
    # ensure_ascii: o console do Windows pode não ser UTF-8; escapes \uXXXX são JSON válido.
    sys.stdout.write(json.dumps(resposta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
