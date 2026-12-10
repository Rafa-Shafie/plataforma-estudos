"""A cópia diária do banco no Cloudflare R2 (ADR 0041).

Aqui fica o que a cópia precisa e não é de nenhum contexto: o nome das cópias, quais apagar,
a conexão do `pg_dump` e o depósito no R2. Quem junta as peças é `scripts/copiar.py`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import boto3
from botocore.config import Config
from sqlalchemy.engine import make_url

from estudos.plataforma.configuracao import ConfiguracaoInvalida

PREFIXO = "diaria/"
MANTER_RECENTES = 30
VARIAVEIS_DO_R2 = (
    "ESTUDOS_R2_ENDERECO",
    "ESTUDOS_R2_BUCKET",
    "ESTUDOS_R2_CHAVE",
    "ESTUDOS_R2_SEGREDO",
)
_FORMATO_DO_INSTANTE = "%Y-%m-%dT%H%M%S"
_NOME = re.compile(r"diaria/estudos-(\d{4}-\d{2}-\d{2}T\d{6})Z\.dump")


def nome_da_copia(instante: datetime) -> str:
    return f"{PREFIXO}estudos-{instante.astimezone(UTC).strftime(_FORMATO_DO_INSTANTE)}Z.dump"


def instante_da_copia(nome: str) -> datetime | None:
    """O instante de uma cópia, ou `None` se o nome não é de uma cópia nossa."""
    achado = _NOME.fullmatch(nome)
    if achado is None:
        return None
    return datetime.strptime(achado[1], _FORMATO_DO_INSTANTE).replace(tzinfo=UTC)


def copias_a_apagar(nomes: Iterable[str], *, manter_recentes: int = MANTER_RECENTES) -> list[str]:
    """Ficam as `manter_recentes` mais novas e a primeira de cada mês, sem prazo (ADR 0041).

    Arquivo cujo nome não é de uma cópia nunca é apagado.
    """
    datadas = sorted(
        (instante, nome) for nome in nomes if (instante := instante_da_copia(nome)) is not None
    )
    manter = {nome for _, nome in datadas[max(len(datadas) - manter_recentes, 0) :]}
    primeiras_do_mes: dict[tuple[int, int], str] = {}
    for instante, nome in datadas:
        primeiras_do_mes.setdefault((instante.year, instante.month), nome)
    manter.update(primeiras_do_mes.values())
    return [nome for _, nome in datadas if nome not in manter]


def ambiente_do_postgres(url: str) -> dict[str, str]:
    """As variáveis do libpq para a URL do banco, para a senha não ir na linha de comando."""
    partes = make_url(url)
    variaveis = {
        "PGHOST": partes.host,
        "PGPORT": None if partes.port is None else str(partes.port),
        "PGUSER": partes.username,
        "PGPASSWORD": None if partes.password is None else str(partes.password),
        "PGDATABASE": partes.database,
        "PGSSLMODE": _um(partes.query.get("sslmode")),
        "PGCHANNELBINDING": _um(partes.query.get("channel_binding")),
    }
    return {nome: valor for nome, valor in variaveis.items() if valor}


def _um(valor: str | Sequence[str] | None) -> str | None:
    if valor is None or isinstance(valor, str):
        return valor
    return valor[-1]


class Deposito(Protocol):
    """Onde as cópias ficam guardadas."""

    def listar(self) -> list[str]: ...
    def enviar(self, arquivo: Path, nome: str) -> None: ...
    def baixar(self, nome: str, destino: Path) -> None: ...
    def tamanho(self, nome: str) -> int: ...
    def apagar(self, nome: str) -> None: ...


class DepositoNoR2:
    """O bucket do R2, pela API compatível com a S3."""

    def __init__(self, *, endereco: str, bucket: str, chave: str, segredo: str) -> None:
        self._bucket = bucket
        self._s3 = boto3.client(
            "s3",
            endpoint_url=endereco,
            aws_access_key_id=chave,
            aws_secret_access_key=segredo,
            region_name="auto",
            # O R2 não aceita as somas extras que o boto3 passou a mandar por padrão.
            config=Config(
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

    def listar(self) -> list[str]:
        paginas = self._s3.get_paginator("list_objects_v2").paginate(
            Bucket=self._bucket, Prefix=PREFIXO
        )
        return [objeto["Key"] for pagina in paginas for objeto in pagina.get("Contents", [])]

    def enviar(self, arquivo: Path, nome: str) -> None:
        self._s3.upload_file(str(arquivo), self._bucket, nome)

    def baixar(self, nome: str, destino: Path) -> None:
        self._s3.download_file(self._bucket, nome, str(destino))

    def tamanho(self, nome: str) -> int:
        return self._s3.head_object(Bucket=self._bucket, Key=nome)["ContentLength"]

    def apagar(self, nome: str) -> None:
        self._s3.delete_object(Bucket=self._bucket, Key=nome)


def deposito_do_ambiente(ambiente: Mapping[str, str]) -> DepositoNoR2:
    faltando = [nome for nome in VARIAVEIS_DO_R2 if not ambiente.get(nome, "").strip()]
    if faltando:
        raise ConfiguracaoInvalida(f"Cópia no R2: defina {', '.join(faltando)}.")
    endereco, bucket, chave, segredo = (ambiente[nome].strip() for nome in VARIAVEIS_DO_R2)
    return DepositoNoR2(endereco=endereco, bucket=bucket, chave=chave, segredo=segredo)
