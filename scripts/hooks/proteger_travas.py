"""Hook PreToolUse do Claude Code: pede confirmação do Rafael antes de mexer nas travas.

As travas são os arquivos que garantem a arquitetura (ADR 0004). Se o agente
pudesse editá-las livremente, poderia afrouxar a própria fiscalização. Este hook
não bloqueia: devolve "ask", e o Claude Code pergunta ao Rafael antes de seguir.

Lê o evento em JSON na entrada padrão. Só usa stdlib (roda com qualquer Python 3.11+).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

# Caminhos relativos à raiz do projeto, sempre com "/".
TRAVAS_ARQUIVO = (".importlinter", ".claude/settings.json", ".claude/settings.local.json")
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


# Tudo entra na main por PR aprovado pelo Rafael: push direto nela ou forçado é negado.
_GIT_PUSH = re.compile(r"\bgit\s+push\b(?P<resto>[^;&|\n]*)")
_ALVO_MAIN = re.compile(r"(?:^|[\s:])main(?=\s|$)")
# A proteção da main no GitHub (.github/protecao-main.json) só muda pela tela, pelo Rafael.
_GH_API = re.compile(r"\bgh\s+api\b(?P<resto>[^;&|\n]*)")
_ALVO_PROTECAO = re.compile(r"/protection\b|/rulesets\b", re.IGNORECASE)
_METODO = re.compile(r"(?:^|\s)(?:-X|--method)(?:\s+|=)?(?P<metodo>[A-Za-z]+)")
_ENVIA_DADOS = re.compile(r"(?:^|\s)(?:-f|-F|--field|--raw-field|--input)(?=[\s=]|$)")
_MERGE_ADMIN = re.compile(r"\bgh\s+pr\s+merge\b[^;&|\n]*\s--admin\b")
_FORCADO = re.compile(r"(?:^|\s)(?:--force\S*|-f|--mirror|--delete|-d|\+\S+)(?=\s|$)")


def bloquear(evento: dict[str, Any]) -> str | None:
    """Devolve o motivo para negar a ação, ou None se ela não é proibida."""
    if evento.get("tool_name", "") not in FERRAMENTAS_DE_SHELL:
        return None
    comando = str((evento.get("tool_input") or {}).get("command", ""))
    if _MERGE_ADMIN.search(comando):
        return "Merge com --admin passaria por cima do CI; é proibido."
    for chamada in _GH_API.finditer(comando):
        resto = chamada.group("resto")
        if not _ALVO_PROTECAO.search(resto):
            continue
        metodo = _METODO.search(resto)
        if (metodo and metodo.group("metodo").upper() != "GET") or _ENVIA_DADOS.search(resto):
            return "Alterar a proteção da main pela API é proibido: só o Rafael, pela tela."
    for push in _GIT_PUSH.finditer(comando):
        resto = push.group("resto")
        if _ALVO_MAIN.search(resto):
            return "Push direto na main é proibido: tudo entra por PR aprovado pelo Rafael."
        if _FORCADO.search(resto):
            return "Push forçado, espelhado ou que apaga branch é proibido."
    return None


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
    negado = bloquear(evento)
    motivo = decidir(evento, raiz)
    if negado is not None:
        decisao, texto = "deny", negado
    elif motivo is not None:
        decisao, texto = "ask", f"{motivo} Exige confirmação do Rafael."
    else:
        return 0
    resposta = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decisao,
            "permissionDecisionReason": texto,
        }
    }
    # ensure_ascii: o console do Windows pode não ser UTF-8; escapes \uXXXX são JSON válido.
    sys.stdout.write(json.dumps(resposta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
