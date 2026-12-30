"""Cópia do banco de produção no R2, e a prova de que ela volta (ADR 0041).

    python scripts/copiar.py fazer  --ambiente C:\\Estudos\\config\\ambiente.env
    python scripts/copiar.py testar --ambiente C:\\Estudos\\config\\ambiente.env

`fazer` copia o banco com o `pg_dump`, envia ao R2, confere o tamanho e só então apaga as
cópias antigas. `testar` baixa a cópia mais nova, restaura num Postgres descartável (precisa do
Docker) e compara a contagem de cada tabela com o banco de produção.
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from psycopg import sql

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    ler_arquivo_de_ambiente,
)
from estudos.plataforma.aviso import (
    VARIAVEL_DO_AVISO_DA_COPIA,
    AvisoInvalido,
    endereco_do_aviso,
    enviar_sinal,
)
from estudos.plataforma.configuracao import ConfiguracaoInvalida
from estudos.plataforma.copia import (
    Deposito,
    ambiente_do_postgres,
    copias_a_apagar,
    deposito_do_ambiente,
    instante_da_copia,
    nome_da_copia,
)
from estudos.plataforma.persistencia.sessao import VARIAVEL_DA_URL

PASTA_DO_POSTGRES = Path("C:/Program Files/PostgreSQL")
IMAGEM_DO_TESTE = "pgvector/pgvector:pg18"
CONTEINER_DO_TESTE = "estudos-teste-de-copia"
_SENHA_DESCARTAVEL = "descartavel"  # banco de teste, só no localhost, apagado ao fim
_SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)

registro = logging.getLogger("copia")

Executor = Callable[[list[str], Mapping[str, str]], str]


class CopiaFalhou(RuntimeError):
    """A cópia ou o teste dela não terminou."""


def achar_programa(nome: str, *, pasta: Path = PASTA_DO_POSTGRES) -> str:
    """No PATH ou, no Windows, na instalação mais nova do PostgreSQL."""
    no_path = shutil.which(nome)
    if no_path is not None:
        return no_path
    instalados = [
        (int(candidato.parent.parent.name), candidato)
        for candidato in pasta.glob(f"*/bin/{nome}.exe")
        if candidato.parent.parent.name.isdigit()
    ]
    if not instalados:
        raise CopiaFalhou(f"Não encontrei o '{nome}'. Instale as ferramentas do PostgreSQL.")
    return str(max(instalados)[1])


def _executar(comando: list[str], ambiente: Mapping[str, str]) -> str:
    resultado = subprocess.run(
        comando,
        env={**os.environ, **ambiente},
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
        creationflags=_SEM_JANELA,
    )
    if resultado.returncode != 0:
        programa = Path(comando[0]).stem
        raise CopiaFalhou(f"{programa} falhou: {resultado.stderr.strip()[-500:]}")
    return resultado.stdout


def fazer(
    configuracao: Mapping[str, str],
    deposito: Deposito,
    *,
    agora: datetime,
    executar: Executor = _executar,
    achar: Callable[[str], str] = achar_programa,
) -> str:
    """Copia, envia, confere e só então apaga as antigas. Devolve o nome da cópia."""
    banco = ambiente_do_postgres(configuracao[VARIAVEL_DA_URL])
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / "copia.dump"
        executar([achar("pg_dump"), "--format=custom", f"--file={arquivo}"], banco)
        executar([achar("pg_restore"), "--list", str(arquivo)], {})
        nome = nome_da_copia(agora)
        deposito.enviar(arquivo, nome)
        tamanho = arquivo.stat().st_size
        if deposito.tamanho(nome) != tamanho:
            raise CopiaFalhou(f"{nome}: o tamanho no R2 não confere. Nada antigo foi apagado.")
    registro.info("cópia guardada: %s (%d bytes)", nome, tamanho)
    for antiga in copias_a_apagar(deposito.listar()):
        deposito.apagar(antiga)
        registro.info("cópia antiga apagada: %s", antiga)
    return nome


def contar_linhas(conexao: str) -> dict[str, int]:
    """Linhas de cada tabela do banco, fora as do próprio Postgres."""
    with psycopg.connect(conexao, connect_timeout=30) as banco:
        tabelas = banco.execute(
            "select table_schema, table_name from information_schema.tables "
            "where table_type = 'BASE TABLE' "
            "and table_schema not in ('pg_catalog', 'information_schema') order by 1, 2"
        ).fetchall()
        contagens = {}
        for esquema, tabela in tabelas:
            consulta = sql.SQL("select count(*) from {}").format(sql.Identifier(esquema, tabela))
            linha = banco.execute(consulta).fetchone()
            contagens[f"{esquema}.{tabela}"] = 0 if linha is None else int(linha[0])
    return contagens


def _esperar(conexao: str, *, segundos: int = 90) -> None:
    limite = time.monotonic() + segundos
    while True:
        try:
            with psycopg.connect(conexao, connect_timeout=3):
                return
        except psycopg.OperationalError as erro:
            if time.monotonic() > limite:
                raise CopiaFalhou("O Postgres de teste não respondeu.") from erro
            time.sleep(1)


def conferir_restauracao(
    configuracao: Mapping[str, str],
    deposito: Deposito,
    *,
    executar: Executor = _executar,
) -> None:
    """Restaura a cópia mais nova num Postgres descartável e compara as contagens."""
    copias = sorted(nome for nome in deposito.listar() if instante_da_copia(nome) is not None)
    if not copias:
        raise CopiaFalhou("Não há cópia no R2 para testar.")
    mais_nova = copias[-1]
    docker = achar_programa("docker")
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / "copia.dump"
        deposito.baixar(mais_nova, arquivo)
        subir = [
            *(docker, "run", "-d", "--rm", "--name", CONTEINER_DO_TESTE),
            *("-e", f"POSTGRES_PASSWORD={_SENHA_DESCARTAVEL}", "-p", "127.0.0.1::5432"),
            IMAGEM_DO_TESTE,
        ]
        executar(subir, {})
        try:
            porta = executar([docker, "port", CONTEINER_DO_TESTE, "5432"], {}).split(":")[-1]
            destino = (
                f"postgresql://postgres:{_SENHA_DESCARTAVEL}@127.0.0.1:{porta.strip()}/postgres"
            )
            _esperar(destino)
            # O `pg_restore` é o de dentro do contêiner: quem roda o teste só precisa do Docker.
            executar([docker, "cp", str(arquivo), f"{CONTEINER_DO_TESTE}:/tmp/copia.dump"], {})
            restaurar = [
                *(docker, "exec", CONTEINER_DO_TESTE, "pg_restore", "--username=postgres"),
                *("--no-owner", "--no-privileges", "--exit-on-error", "--dbname=postgres"),
                "/tmp/copia.dump",
            ]
            executar(restaurar, {})
            restaurado = contar_linhas(destino)
        finally:
            executar([docker, "stop", CONTEINER_DO_TESTE], {})
    producao = contar_linhas(configuracao[VARIAVEL_DA_URL].replace("+psycopg", "", 1))
    for tabela, linhas in producao.items():
        registro.info("%s: %s no banco, %s na cópia", tabela, linhas, restaurado.get(tabela))
    if restaurado != producao:
        raise CopiaFalhou(
            f"{mais_nova} não bate com o banco. Se você usou o app depois da cópia, "
            "faça uma cópia nova e teste de novo."
        )
    registro.info("restauração conferida: %s", mais_nova)


def _configurar_registro(arquivo: Path | None) -> None:
    saidas: list[logging.Handler] = []
    if arquivo is not None:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        saidas.append(logging.FileHandler(arquivo, encoding="utf-8"))
    # Com o pythonw (tarefa agendada) não existe saída de erro.
    if sys.stderr is not None:
        saidas.append(logging.StreamHandler())
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", handlers=saidas)
    registro.setLevel(logging.INFO)


def _endereco_do_aviso(configuracao: Mapping[str, str]) -> str | None:
    try:
        return endereco_do_aviso(configuracao, VARIAVEL_DO_AVISO_DA_COPIA)
    except AvisoInvalido as erro:
        # Um aviso mal configurado não impede a cópia; só deixa de avisar.
        registro.warning("%s", erro)
        return None


def _avisar(endereco: str | None, *, falhou: bool) -> None:
    if endereco is not None and not enviar_sinal(endereco, falhou=falhou):
        registro.warning("o healthchecks.io não recebeu o sinal da cópia")


def main(argumentos: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Cópia do banco de produção no R2.")
    parser.add_argument("acao", choices=["fazer", "testar"])
    parser.add_argument("--ambiente", type=Path, required=True, help="arquivo de configuração")
    parser.add_argument("--log", type=Path, help="grava o que aconteceu neste arquivo")
    opcoes = parser.parse_args(argumentos)
    if not opcoes.ambiente.is_file():
        parser.error(f"arquivo de configuração não encontrado: {opcoes.ambiente}")
    _configurar_registro(opcoes.log)

    aviso: str | None = None
    try:
        configuracao = ler_arquivo_de_ambiente(opcoes.ambiente)
        aviso = _endereco_do_aviso(configuracao) if opcoes.acao == "fazer" else None
        deposito = deposito_do_ambiente(configuracao)
        if opcoes.acao == "fazer":
            fazer(configuracao, deposito, agora=datetime.now(UTC))
        else:
            conferir_restauracao(configuracao, deposito)
    except (ArquivoDeAmbienteInvalido, ConfiguracaoInvalida, CopiaFalhou) as erro:
        registro.error("%s", erro)
        _avisar(aviso, falhou=True)
        return 1
    except Exception:
        # Sem tela quando roda agendado: o que der errado precisa ficar no registro.
        registro.exception("a cópia falhou")
        _avisar(aviso, falhou=True)
        return 1
    _avisar(aviso, falhou=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
