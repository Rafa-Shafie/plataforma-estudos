"""A cópia diária: nunca apagar antes de a nova estar guardada (ADR 0041)."""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from zoneinfo import ZoneInfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from estudos.plataforma.configuracao import ConfiguracaoInvalida
from estudos.plataforma.copia import (
    ambiente_do_postgres,
    copias_a_apagar,
    deposito_do_ambiente,
    instante_da_copia,
    nome_da_copia,
)

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "copiar.py"
INICIO = datetime(2026, 10, 1, 15, 0, tzinfo=UTC)
URL = "postgresql+psycopg://dono:s%40nha@host.exemplo/banco?sslmode=require&channel_binding=require"


def _diarias(quantas: int) -> list[str]:
    return [nome_da_copia(INICIO + timedelta(days=dia)) for dia in range(quantas)]


def test_o_nome_da_copia_guarda_o_instante_em_utc() -> None:
    instante = datetime(2026, 12, 10, 12, 0, 5, tzinfo=ZoneInfo("America/Sao_Paulo"))

    nome = nome_da_copia(instante)

    assert nome == "diaria/estudos-2026-12-10T150005Z.dump"
    assert instante_da_copia(nome) == instante


def test_ficam_as_trinta_ultimas_e_a_primeira_de_cada_mes() -> None:
    nomes = _diarias(100)  # de 1º de outubro a 8 de janeiro

    apagadas = set(copias_a_apagar(nomes))

    mantidas = [nome for nome in nomes if nome not in apagadas]
    primeiras = [nomes[0], nomes[31], nomes[61]]  # outubro, novembro e dezembro
    assert mantidas == primeiras + nomes[-30:]


def test_com_menos_de_trinta_nada_e_apagado() -> None:
    assert copias_a_apagar(_diarias(30)) == []


def test_arquivo_que_nao_e_copia_nunca_e_apagado() -> None:
    estranhos = ["diaria/anotacao.txt", "outra/estudos-2026-01-01T000000Z.dump", "diaria/"]

    apagadas = copias_a_apagar(estranhos + _diarias(60), manter_recentes=1)

    assert not set(estranhos) & set(apagadas)


@given(
    dias=st.sets(st.integers(min_value=0, max_value=800), max_size=80),
    manter=st.integers(min_value=1, max_value=40),
)
def test_as_mais_novas_e_a_primeira_de_cada_mes_nunca_saem(dias: set[int], manter: int) -> None:
    nomes = [nome_da_copia(INICIO + timedelta(days=dia)) for dia in sorted(dias)]

    apagadas = set(copias_a_apagar(nomes, manter_recentes=manter))

    meses_vistos: set[str] = set()
    for nome in nomes:
        mes = nome.removeprefix("diaria/estudos-")[:7]
        if mes not in meses_vistos:
            meses_vistos.add(mes)
            assert nome not in apagadas
    assert not apagadas & set(nomes[-manter:])


def test_a_senha_vai_para_o_ambiente_e_nao_para_a_linha_de_comando() -> None:
    assert ambiente_do_postgres(URL) == {
        "PGHOST": "host.exemplo",
        "PGUSER": "dono",
        "PGPASSWORD": "s@nha",
        "PGDATABASE": "banco",
        "PGSSLMODE": "require",
        "PGCHANNELBINDING": "require",
    }


def test_sem_as_variaveis_do_r2_a_mensagem_diz_quais_faltam() -> None:
    with pytest.raises(ConfiguracaoInvalida, match="ESTUDOS_R2_CHAVE, ESTUDOS_R2_SEGREDO"):
        deposito_do_ambiente(
            {"ESTUDOS_R2_ENDERECO": "https://x.example", "ESTUDOS_R2_BUCKET": "estudos-copias"}
        )


class _DepositoDeMentira:
    def __init__(self, existentes: list[str], *, tamanho_errado: bool = False) -> None:
        self.objetos = dict.fromkeys(existentes, 1)
        self.apagados: list[str] = []
        self._tamanho_errado = tamanho_errado

    def listar(self) -> list[str]:
        return list(self.objetos)

    def enviar(self, arquivo: Path, nome: str) -> None:
        self.objetos[nome] = arquivo.stat().st_size

    def baixar(self, nome: str, destino: Path) -> None:
        raise NotImplementedError

    def tamanho(self, nome: str) -> int:
        return self.objetos[nome] + (1 if self._tamanho_errado else 0)

    def apagar(self, nome: str) -> None:
        del self.objetos[nome]
        self.apagados.append(nome)


@pytest.fixture
def copiar(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("copiar", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "copiar", modulo)
    spec.loader.exec_module(modulo)
    return modulo


def _pg_de_mentira(comando: list[str], ambiente: Mapping[str, str]) -> str:
    for argumento in comando:
        if argumento.startswith("--file="):
            Path(argumento.removeprefix("--file=")).write_bytes(b"copia")
    assert "s@nha" not in " ".join(comando)
    return ""


def test_a_copia_e_enviada_e_so_depois_as_antigas_saem(copiar: ModuleType) -> None:
    deposito = _DepositoDeMentira(_diarias(40))

    nome = copiar.fazer(
        {"ESTUDOS_BANCO_URL": URL},
        deposito,
        agora=datetime(2026, 12, 10, 15, 0, tzinfo=UTC),
        executar=_pg_de_mentira,
        achar=lambda programa: programa,
    )

    assert deposito.objetos[nome] == len(b"copia")
    assert deposito.apagados
    assert nome not in deposito.apagados


def test_se_o_pg_dump_falha_nada_e_enviado_nem_apagado(copiar: ModuleType) -> None:
    deposito = _DepositoDeMentira(_diarias(40))

    def falha(comando: list[str], ambiente: Mapping[str, str]) -> str:
        raise copiar.CopiaFalhou("pg_dump falhou")

    with pytest.raises(copiar.CopiaFalhou):
        copiar.fazer(
            {"ESTUDOS_BANCO_URL": URL},
            deposito,
            agora=INICIO,
            executar=falha,
            achar=lambda programa: programa,
        )

    assert deposito.listar() == _diarias(40)


def test_se_o_tamanho_no_r2_nao_confere_nada_antigo_e_apagado(copiar: ModuleType) -> None:
    deposito = _DepositoDeMentira(_diarias(40), tamanho_errado=True)

    with pytest.raises(copiar.CopiaFalhou, match="tamanho"):
        copiar.fazer(
            {"ESTUDOS_BANCO_URL": URL},
            deposito,
            agora=datetime(2026, 12, 10, 15, 0, tzinfo=UTC),
            executar=_pg_de_mentira,
            achar=lambda programa: programa,
        )

    assert deposito.apagados == []


def test_sem_copia_no_r2_o_teste_avisa(copiar: ModuleType) -> None:
    with pytest.raises(copiar.CopiaFalhou, match="Não há cópia"):
        copiar.conferir_restauracao({"ESTUDOS_BANCO_URL": URL}, _DepositoDeMentira([]))


def test_acha_o_programa_na_instalacao_mais_nova(
    copiar: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(copiar.shutil, "which", lambda nome: None)
    for versao in ("9", "17", "18"):
        (tmp_path / versao / "bin").mkdir(parents=True)
        (tmp_path / versao / "bin" / "pg_dump.exe").touch()

    assert copiar.achar_programa("pg_dump", pasta=tmp_path) == str(
        tmp_path / "18" / "bin" / "pg_dump.exe"
    )
    with pytest.raises(copiar.CopiaFalhou, match="pg_restore"):
        copiar.achar_programa("pg_restore", pasta=tmp_path)


def test_o_teste_de_restauracao_so_precisa_do_docker(
    copiar: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Roda no Cloud Shell, sem o PostgreSQL instalado (ADR 0065)."""
    nome = "diaria/estudos-2026-01-02T120000Z.dump"
    comandos: list[list[str]] = []
    pedidos: list[str] = []

    def executar(comando: list[str], _: object) -> str:
        comandos.append(comando)
        return "127.0.0.1:54321" if comando[1] == "port" else ""

    def achar(programa: str) -> str:
        pedidos.append(programa)
        return programa

    class Deposito(_DepositoDeMentira):
        def baixar(self, nome: str, destino: Path) -> None:
            destino.write_bytes(b"copia")

    monkeypatch.setattr(copiar, "achar_programa", achar)
    monkeypatch.setattr(copiar, "_esperar", lambda *_, **__: None)
    monkeypatch.setattr(copiar, "contar_linhas", lambda _: {"a.b": 1})

    copiar.conferir_restauracao({"ESTUDOS_BANCO_URL": URL}, Deposito([nome]), executar=executar)

    assert set(pedidos) == {"docker"}
    assert [comando[1] for comando in comandos] == ["run", "port", "cp", "exec", "stop"]
    restaurar = comandos[3]
    assert restaurar[2:4] == [copiar.CONTEINER_DO_TESTE, "pg_restore"]
    assert "--exit-on-error" in restaurar
