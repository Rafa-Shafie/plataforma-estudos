"""Teste-sentinela: prova que cada contrato do import-linter barra uma violação real.

Para cada caso, copia o código para uma pasta temporária, planta uma violação
e exige que o lint-imports reprove citando o contrato esperado. Se alguém
afrouxar um contrato do .importlinter, o caso correspondente deixa de falhar
e este teste quebra (ADR 0004).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ_DO_PROJETO = Path(__file__).resolve().parents[2]

LINT_IMPORTS = "from importlinter.cli import lint_imports_command; lint_imports_command()"

# (arquivo plantado dentro de src/estudos, conteúdo, trecho do nome do contrato que deve quebrar)
VIOLACOES = [
    pytest.param(
        "conhecimento/dominio/violacao.py",
        "import estudos.conhecimento.adaptadores.saida\n",
        "Camadas de cada contexto",
        id="dominio-importa-adaptador",
    ),
    pytest.param(
        "pratica/dominio/violacao.py",
        "import estudos.pratica.aplicacao\n",
        "Camadas de cada contexto",
        id="dominio-importa-aplicacao",
    ),
    pytest.param(
        "pratica/dominio/violacao.py",
        "import estudos.conhecimento.dominio\n",
        "Pratica so enxerga os contratos",
        id="dominio-de-um-contexto-importa-dominio-de-outro",
    ),
    pytest.param(
        "avaliacao/aplicacao/violacao.py",
        "import estudos.pratica.adaptadores.saida\n",
        "Avaliacao so enxerga os contratos",
        id="aplicacao-importa-adaptador-de-outro-contexto",
    ),
    pytest.param(
        "curriculo/dominio/violacao.py",
        "import estudos.conhecimento.dominio\n",
        "Curriculo so enxerga os contratos",
        id="curriculo-importa-dominio-de-outro",
    ),
    pytest.param(
        "pratica/aplicacao/violacao.py",
        "import estudos.curriculo.dominio\n",
        "Pratica so enxerga os contratos",
        id="outro-contexto-importa-dominio-do-curriculo",
    ),
    pytest.param(
        "curriculo/aplicacao/violacao.py",
        "import sqlalchemy\n",
        "Dominio, aplicacao e contratos nao importam framework",
        id="curriculo-importa-banco",
    ),
    pytest.param(
        "compartilhado/violacao.py",
        "import estudos.conhecimento.contratos\n",
        "Compartilhado nao importa contexto",
        id="compartilhado-importa-contexto",
    ),
    pytest.param(
        "ingestao/contratos/violacao.py",
        "import estudos.ingestao.dominio\n",
        "Contratos nao importam dominio",
        id="contratos-importam-dominio",
    ),
    pytest.param(
        "conhecimento/aplicacao/violacao.py",
        "import estudos.plataforma\n",
        "Nenhum contexto importa a plataforma",
        id="contexto-importa-plataforma",
    ),
    pytest.param(
        "pratica/dominio/violacao.py",
        "import sqlalchemy\n",
        "Dominio, aplicacao e contratos nao importam framework",
        id="dominio-importa-banco",
    ),
    pytest.param(
        "avaliacao/aplicacao/violacao.py",
        "import fastapi\n",
        "Dominio, aplicacao e contratos nao importam framework",
        id="aplicacao-importa-framework-web",
    ),
    pytest.param(
        "pratica/aplicacao/violacao.py",
        "import fsrs\n",
        "Dominio, aplicacao e contratos nao importam framework",
        id="aplicacao-importa-fsrs",
    ),
    pytest.param(
        "pratica/adaptadores/saida/violacao.py",
        "import neo4j\n",
        "Neo4j so entra em adaptadores de saida",
        id="neo4j-fora-da-projecao",
    ),
    pytest.param(
        "conhecimento/adaptadores/saida/violacao.py",
        "import anthropic\n",
        "SDK de LLM so entra",
        id="sdk-de-llm-fora-da-ingestao",
    ),
]

# Imports legítimos que NÃO podem ser barrados (evita contratos agressivos demais).
PERMITIDOS = [
    pytest.param(
        "pratica/dominio/permitido.py",
        "import estudos.conhecimento.contratos\n",
        id="dominio-importa-contratos-de-outro-contexto",
    ),
    pytest.param(
        "pratica/aplicacao/permitido.py",
        "import estudos.pratica.dominio\nimport estudos.compartilhado.relogio\n",
        id="aplicacao-importa-dominio-e-compartilhado",
    ),
    pytest.param(
        "pratica/adaptadores/saida/permitido.py",
        "import estudos.pratica.aplicacao\nimport sqlalchemy\n",
        id="adaptador-importa-aplicacao-e-banco",
    ),
    pytest.param(
        "conhecimento/adaptadores/saida/permitido.py",
        "import neo4j\n",
        id="projecao-do-grafo-importa-neo4j",
    ),
    pytest.param(
        "ingestao/adaptadores/saida/permitido.py",
        "import anthropic\n",
        id="embeddings-importa-sdk-de-llm",
    ),
    pytest.param(
        "pratica/adaptadores/saida/permitido_fsrs.py",
        "import fsrs\n",
        id="agendador-importa-fsrs",
    ),
    pytest.param(
        "plataforma/permitido.py",
        "import estudos.conhecimento.adaptadores.entrada\nimport fastapi\n",
        id="plataforma-importa-tudo",
    ),
]


def _copiar_projeto(destino: Path) -> None:
    shutil.copytree(
        RAIZ_DO_PROJETO / "src",
        destino / "src",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    shutil.copy(RAIZ_DO_PROJETO / ".importlinter", destino / ".importlinter")
    shutil.copy(RAIZ_DO_PROJETO / "pyproject.toml", destino / "pyproject.toml")


# Relógio e acaso fora das portas: o ruff (banned-api) precisa reprovar no núcleo.
RELOGIO_E_ACASO_PROIBIDOS = [
    pytest.param(
        "pratica/dominio/violacao.py",
        "from datetime import datetime\n\nAGORA = datetime.now()\n",
        id="dominio-chama-datetime-now",
    ),
    pytest.param(
        "pratica/aplicacao/violacao.py",
        "import time\n\nAGORA = time.time()\n",
        id="aplicacao-chama-time-time",
    ),
    pytest.param(
        "avaliacao/dominio/violacao.py",
        "import random\n\nSORTE = random.random()\n",
        id="dominio-usa-random",
    ),
    pytest.param(
        "pratica/dominio/violacao.py",
        "from uuid import uuid4\n\nNOVO = uuid4()\n",
        id="dominio-chama-uuid4",
    ),
]


def _ruff(pasta: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--no-cache", "src"],
        cwd=pasta,
        env={**os.environ, "PYTHONUTF8": "1"},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _lint_imports(pasta: Path) -> subprocess.CompletedProcess[str]:
    ambiente = {
        **os.environ,
        "PYTHONPATH": str(pasta / "src"),
        "PYTHONUTF8": "1",
    }
    return subprocess.run(
        [sys.executable, "-c", LINT_IMPORTS, ".importlinter"],
        cwd=pasta,
        env=ambiente,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _plantar(pasta: Path, arquivo: str, conteudo: str) -> None:
    alvo = pasta / "src" / "estudos" / arquivo
    alvo.write_text(conteudo, encoding="utf-8")


def test_base_limpa_passa(tmp_path: Path) -> None:
    _copiar_projeto(tmp_path)
    resultado = _lint_imports(tmp_path)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


@pytest.mark.parametrize(("arquivo", "conteudo", "contrato"), VIOLACOES)
def test_violacao_e_barrada(tmp_path: Path, arquivo: str, conteudo: str, contrato: str) -> None:
    _copiar_projeto(tmp_path)
    _plantar(tmp_path, arquivo, conteudo)
    resultado = _lint_imports(tmp_path)
    saida = resultado.stdout + resultado.stderr
    assert resultado.returncode != 0, f"A violação passou despercebida:\n{saida}"
    assert "BROKEN" in saida
    assert contrato in saida, f"O contrato esperado não quebrou:\n{saida}"


@pytest.mark.parametrize(("arquivo", "conteudo"), RELOGIO_E_ACASO_PROIBIDOS)
def test_relogio_e_acaso_fora_da_porta_sao_barrados(
    tmp_path: Path, arquivo: str, conteudo: str
) -> None:
    _copiar_projeto(tmp_path)
    assert _ruff(tmp_path).returncode == 0, "A base limpa deveria passar no ruff."
    _plantar(tmp_path, arquivo, conteudo)
    resultado = _ruff(tmp_path)
    saida = resultado.stdout + resultado.stderr
    assert resultado.returncode != 0, f"A violação passou despercebida:\n{saida}"
    assert "TID251" in saida


def test_relogio_do_sistema_e_permitido_no_adaptador(tmp_path: Path) -> None:
    _copiar_projeto(tmp_path)
    _plantar(
        tmp_path,
        "pratica/adaptadores/saida/relogio_do_sistema.py",
        "from datetime import UTC, datetime\n\nAGORA = datetime.now(UTC)\n",
    )
    resultado = _ruff(tmp_path)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


@pytest.mark.parametrize(("arquivo", "conteudo"), PERMITIDOS)
def test_import_legitimo_passa(tmp_path: Path, arquivo: str, conteudo: str) -> None:
    _copiar_projeto(tmp_path)
    _plantar(tmp_path, arquivo, conteudo)
    resultado = _lint_imports(tmp_path)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
