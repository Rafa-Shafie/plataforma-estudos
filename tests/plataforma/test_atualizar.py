"""A atualização da cópia de produção: passos em ordem, só avança e para na primeira falha."""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "atualizar.py"


@pytest.fixture
def atualizar(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("atualizar", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    # O @dataclass do script procura o módulo em sys.modules.
    monkeypatch.setitem(sys.modules, "atualizar", modulo)
    spec.loader.exec_module(modulo)
    return modulo


def _achar(nome: str) -> str:
    return f"/ferramentas/{nome}"


def test_os_passos_seguem_a_ordem_e_so_avancam_a_main(
    atualizar: ModuleType, tmp_path: Path
) -> None:
    etapas = atualizar.passos(
        tmp_path, arquivo_de_ambiente=Path("amb.env"), achar=_achar, python="py"
    )

    assert [(p.nome, p.comando) for p in etapas] == [
        ("baixar a main", ["/ferramentas/git", "fetch", "origin", "main"]),
        ("avançar para a main", ["/ferramentas/git", "merge", "--ff-only", "origin/main"]),
        ("dependências do back-end", ["/ferramentas/uv", "sync", "--frozen", "--no-dev"]),
        ("dependências do front", ["/ferramentas/npm", "ci"]),
        ("compilar a PWA", ["/ferramentas/npm", "run", "build"]),
        (
            "cópia antes de migrar",
            ["py", "scripts/copiar.py", "fazer", "--ambiente", "amb.env"],
        ),
        ("migrações do banco", ["py", "-m", "alembic", "upgrade", "head"]),
    ]
    assert {p.nome: p.pasta for p in etapas if p.pasta != tmp_path} == {
        "dependências do front": tmp_path / "web",
        "compilar a PWA": tmp_path / "web",
    }


def test_ferramenta_ausente_diz_qual(atualizar: ModuleType, tmp_path: Path) -> None:
    with pytest.raises(atualizar.FerramentaAusente, match="npm"):
        atualizar.passos(
            tmp_path,
            arquivo_de_ambiente=tmp_path,
            achar=lambda nome: None if nome == "npm" else _achar(nome),
        )


def test_o_ambiente_junta_o_arquivo_e_o_que_ja_estava_definido(
    atualizar: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("JA_DEFINIDA", "do-ambiente")
    monkeypatch.delenv("UV_PYTHON_INSTALL_DIR", raising=False)

    ambiente = atualizar.ambiente_dos_passos(
        tmp_path / "app", {"JA_DEFINIDA": "do-arquivo", "NOVA": "do-arquivo"}
    )

    assert ambiente["JA_DEFINIDA"] == "do-ambiente"
    assert ambiente["NOVA"] == "do-arquivo"
    assert ambiente["PYTHONUTF8"] == "1"
    assert "UV_PYTHON_INSTALL_DIR" not in ambiente
    assert ambiente["UV_LINK_MODE"] == "copy"


def test_o_python_ao_lado_da_copia_e_o_que_o_uv_usa(
    atualizar: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("UV_PYTHON_INSTALL_DIR", raising=False)
    (tmp_path / "python").mkdir()

    ambiente = atualizar.ambiente_dos_passos(tmp_path / "app", {})

    assert ambiente["UV_PYTHON_INSTALL_DIR"] == str(tmp_path / "python")


def _configuracao(pasta: Path) -> Path:
    caminho = pasta / "ambiente.env"
    caminho.write_text("ESTUDOS_BANCO_URL=postgresql+psycopg://u:s@h/b\n", encoding="utf-8")
    return caminho


def test_para_na_primeira_falha_e_devolve_o_codigo_dela(
    atualizar: ModuleType, tmp_path: Path
) -> None:
    feitos: list[str] = []

    def executar(passo: Any, ambiente: Mapping[str, str]) -> int:
        feitos.append(passo.nome)
        return 3 if len(feitos) == 2 else 0

    codigo = atualizar.main(
        ["--ambiente", str(_configuracao(tmp_path))],
        raiz=tmp_path / "app",
        executar=executar,
        achar=_achar,
        com_servico=lambda: False,
    )

    assert codigo == 3
    assert feitos == ["baixar a main", "avançar para a main"]


def test_com_tudo_certo_roda_todos_os_passos_com_a_configuracao(
    atualizar: ModuleType, tmp_path: Path
) -> None:
    vistos: list[Mapping[str, str]] = []

    def executar(passo: Any, ambiente: Mapping[str, str]) -> int:
        vistos.append(ambiente)
        return 0

    codigo = atualizar.main(
        ["--ambiente", str(_configuracao(tmp_path))],
        raiz=tmp_path / "app",
        executar=executar,
        achar=_achar,
        com_servico=lambda: False,
    )

    assert codigo == 0
    assert len(vistos) == 7
    assert all(v["ESTUDOS_BANCO_URL"] == "postgresql+psycopg://u:s@h/b" for v in vistos)


def test_sem_o_arquivo_de_configuracao_nada_roda(atualizar: ModuleType, tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        atualizar.main([], raiz=tmp_path, achar=_achar)
    with pytest.raises(SystemExit):
        atualizar.main(["--ambiente", str(tmp_path / "nao-existe.env")], raiz=tmp_path)


def test_com_o_servico_ele_para_antes_de_instalar_e_volta_no_fim(
    atualizar: ModuleType, tmp_path: Path
) -> None:
    etapas = atualizar.passos(
        tmp_path, arquivo_de_ambiente=Path("amb.env"), achar=_achar, com_servico=True
    )

    nomes = [p.nome for p in etapas]
    assert nomes[2] == "parar o servidor"
    assert nomes[-1] == "ligar o servidor"
    assert nomes.index("dependências do back-end") > nomes.index("parar o servidor")
    assert etapas[2].comando[-1] == "Stop-Service -Name estudos-api -ErrorAction Stop"


def test_se_uma_etapa_falha_com_o_servidor_parado_ele_e_ligado_de_novo(
    atualizar: ModuleType, tmp_path: Path
) -> None:
    feitos: list[str] = []

    def executar(passo: Any, ambiente: Mapping[str, str]) -> int:
        feitos.append(passo.nome)
        return 5 if passo.nome == "compilar a PWA" else 0

    codigo = atualizar.main(
        ["--ambiente", str(_configuracao(tmp_path))],
        raiz=tmp_path / "app",
        executar=executar,
        achar=_achar,
        com_servico=lambda: True,
    )

    assert codigo == 5
    assert feitos[-2:] == ["compilar a PWA", "ligar o servidor"]
    assert "migrações do banco" not in feitos
