"""Testa o hook que pede confirmação antes de o agente mexer nas travas (ADR 0004)."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

RAIZ_DO_PROJETO = Path(__file__).resolve().parents[2]
SCRIPT = RAIZ_DO_PROJETO / "scripts" / "hooks" / "proteger_travas.py"
RAIZ_WINDOWS = r"C:\Users\rafae\plataforma-estudos"


def _carregar() -> ModuleType:
    spec = importlib.util.spec_from_file_location("proteger_travas", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


hook = _carregar()


@pytest.mark.parametrize(
    "caminho",
    [
        r"C:\Users\rafae\plataforma-estudos\.importlinter",
        r"c:\users\rafae\plataforma-estudos\.github\workflows\ci.yml",
        r"C:\Users\rafae\plataforma-estudos\docs\adr\0004-arquitetura-garantida-por-ferramenta.md",
        r"C:\Users\rafae\plataforma-estudos\.claude\settings.json",
        r"C:\Users\rafae\plataforma-estudos\.claude\settings.local.json",
        r"C:\Users\rafae\plataforma-estudos\scripts\hooks\proteger_travas.py",
        "docs/adr/0017-nova.md",
    ],
)
@pytest.mark.parametrize("ferramenta", ["Edit", "Write", "MultiEdit"])
def test_editar_trava_pede_confirmacao(ferramenta: str, caminho: str) -> None:
    evento = {"tool_name": ferramenta, "tool_input": {"file_path": caminho}}
    assert hook.decidir(evento, RAIZ_WINDOWS) is not None


@pytest.mark.parametrize(
    "caminho",
    [
        r"C:\Users\rafae\plataforma-estudos\src\estudos\pratica\dominio\card.py",
        r"C:\Users\rafae\plataforma-estudos\docs\dominio\glossario.md",
        r"C:\Users\rafae\plataforma-estudos\CLAUDE.md",
        r"C:\Users\rafae\plataforma-estudos\scripts\ci.py",
    ],
)
def test_editar_codigo_comum_e_liberado(caminho: str) -> None:
    evento = {"tool_name": "Edit", "tool_input": {"file_path": caminho}}
    assert hook.decidir(evento, RAIZ_WINDOWS) is None


@pytest.mark.parametrize(
    "comando",
    [
        "sed -i 's/forbidden/independence/' .importlinter",
        "rm -rf .github",
        r"Remove-Item docs\adr\0004-arquitetura-garantida-por-ferramenta.md",
        "echo '{}' > .claude/settings.json",
    ],
)
@pytest.mark.parametrize("ferramenta", ["Bash", "PowerShell"])
def test_shell_que_menciona_trava_pede_confirmacao(ferramenta: str, comando: str) -> None:
    evento = {"tool_name": ferramenta, "tool_input": {"command": comando}}
    assert hook.decidir(evento, RAIZ_WINDOWS) is not None


def test_shell_comum_e_liberado() -> None:
    evento = {"tool_name": "Bash", "tool_input": {"command": "uv run python scripts/ci.py"}}
    assert hook.decidir(evento, RAIZ_WINDOWS) is None


@pytest.mark.parametrize(
    "comando",
    [
        "git push origin main",
        "git push -u origin main",
        "git push origin HEAD:main",
        "git push --force origin f0-fundacao",
        "git push --force-with-lease origin f0-fundacao",
        "git push -f origin f0-fundacao",
        "git push origin +f0-fundacao",
        "git push origin --delete f0-fundacao",
        "git status && git push origin main",
        "gh pr merge 1 --squash --admin",
    ],
)
@pytest.mark.parametrize("ferramenta", ["Bash", "PowerShell"])
def test_push_na_main_ou_forcado_e_negado(ferramenta: str, comando: str) -> None:
    evento = {"tool_name": ferramenta, "tool_input": {"command": comando}}
    assert hook.bloquear(evento) is not None


@pytest.mark.parametrize(
    "comando",
    [
        "git push -u origin f0-fundacao",
        "git push origin feature/maintenance",
        "git push",
        "git log origin/main..HEAD",
        "gh pr create --base main --head f0-fundacao",
        "gh pr merge 1 --squash --delete-branch",
    ],
)
def test_push_de_branch_e_liberado(comando: str) -> None:
    evento = {"tool_name": "Bash", "tool_input": {"command": comando}}
    assert hook.bloquear(evento) is None


PROTECAO = "repos/Rafa-Shafie/plataforma-estudos/branches/main/protection"


@pytest.mark.parametrize(
    "comando",
    [
        f"gh api -X DELETE {PROTECAO}",
        f"gh api --method PUT {PROTECAO} --input .github/protecao-main.json",
        f"gh api {PROTECAO}/enforce_admins -X DELETE",
        f"gh api --method=PATCH {PROTECAO}/required_status_checks -F strict=false",
        f"gh api {PROTECAO}/required_status_checks -f strict=false",
        "gh api repos/Rafa-Shafie/plataforma-estudos/rulesets -f name=livre",
        f"git status; gh api -X delete {PROTECAO}",
    ],
)
@pytest.mark.parametrize("ferramenta", ["Bash", "PowerShell"])
def test_alterar_protecao_da_main_e_negado(ferramenta: str, comando: str) -> None:
    evento = {"tool_name": ferramenta, "tool_input": {"command": comando}}
    assert hook.bloquear(evento) is not None


@pytest.mark.parametrize(
    "comando",
    [
        f"gh api {PROTECAO}",
        f"gh api -X GET {PROTECAO} --jq .enforce_admins.enabled",
        "gh api repos/Rafa-Shafie/plataforma-estudos/rulesets",
        "gh api repos/Rafa-Shafie/plataforma-estudos/pulls -f title=x",
    ],
)
def test_consultar_protecao_e_liberado(comando: str) -> None:
    evento = {"tool_name": "Bash", "tool_input": {"command": comando}}
    assert hook.bloquear(evento) is None


def _rodar(evento: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(evento),
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(RAIZ_DO_PROJETO), "PYTHONUTF8": "1"},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def test_processo_devolve_ask_no_formato_do_claude_code() -> None:
    evento = {
        "tool_name": "Edit",
        "tool_input": {"file_path": str(RAIZ_DO_PROJETO / ".importlinter")},
    }
    resultado = _rodar(evento)
    assert resultado.returncode == 0
    saida = json.loads(resultado.stdout)["hookSpecificOutput"]
    assert saida["hookEventName"] == "PreToolUse"
    assert saida["permissionDecision"] == "ask"
    assert "confirmação do Rafael" in saida["permissionDecisionReason"]


def test_processo_devolve_deny_para_push_na_main() -> None:
    resultado = _rodar({"tool_name": "Bash", "tool_input": {"command": "git push origin main"}})
    assert resultado.returncode == 0
    saida = json.loads(resultado.stdout)["hookSpecificOutput"]
    assert saida["permissionDecision"] == "deny"


def test_processo_fica_em_silencio_quando_liberado() -> None:
    evento = {"tool_name": "Edit", "tool_input": {"file_path": str(RAIZ_DO_PROJETO / "README.md")}}
    resultado = _rodar(evento)
    assert resultado.returncode == 0
    assert resultado.stdout == ""
