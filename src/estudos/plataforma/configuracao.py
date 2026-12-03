"""Configuração do Rafael, lida das variáveis de ambiente (ADR 0016 e ADR 0023).

Os padrões são os valores decididos nas ADRs 0018 e 0021. Só a URL do banco é obrigatória.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from estudos.plataforma.persistencia.sessao import VARIAVEL_DA_URL, BancoNaoConfigurado
from estudos.pratica.dominio.parametros import ParametrosDeRevisao

VARIAVEL_DO_LIMITE_DE_NOVOS = "ESTUDOS_LIMITE_DE_NOVOS"
VARIAVEL_DO_FUSO = "ESTUDOS_FUSO"
VARIAVEL_DA_VIRADA_DO_DIA = "ESTUDOS_VIRADA_DO_DIA"
VARIAVEL_DA_RETENCAO = "ESTUDOS_RETENCAO_DESEJADA"
VARIAVEL_DA_PASTA_DO_FRONT = "ESTUDOS_PASTA_DO_FRONT"

LIMITE_DE_NOVOS_PADRAO = 10
FUSO_PADRAO = "America/Sao_Paulo"
VIRADA_DO_DIA_PADRAO = time(3, 0)
RETENCAO_DESEJADA_PADRAO = 0.9
# A PWA compilada (`npm run build` em web/). Se a pasta não existir, a API sobe sem ela.
PASTA_DO_FRONT_PADRAO = Path(__file__).resolve().parents[3] / "web" / "dist"


class ConfiguracaoInvalida(RuntimeError):
    """Uma variável de ambiente tem um valor que não faz sentido."""


@dataclass(frozen=True)
class Configuracao:
    banco_url: str
    limite_de_novos_por_dia: int = LIMITE_DE_NOVOS_PADRAO
    fuso: str = FUSO_PADRAO
    virada_do_dia: time = VIRADA_DO_DIA_PADRAO
    retencao_desejada: float = RETENCAO_DESEJADA_PADRAO
    pasta_do_front: Path = PASTA_DO_FRONT_PADRAO

    def parametros_de_revisao(self) -> ParametrosDeRevisao:
        return ParametrosDeRevisao(
            limite_de_novos_por_dia=self.limite_de_novos_por_dia,
            fuso=ZoneInfo(self.fuso),
            virada_do_dia=self.virada_do_dia,
        )

    @classmethod
    def do_ambiente(cls, ambiente: Mapping[str, str] | None = None) -> Configuracao:
        env = os.environ if ambiente is None else ambiente
        banco_url = env.get(VARIAVEL_DA_URL)
        if not banco_url:
            raise BancoNaoConfigurado(
                f"Defina {VARIAVEL_DA_URL}, por exemplo "
                "postgresql+psycopg://usuario:senha@host/banco."
            )
        return cls(
            banco_url=banco_url,
            limite_de_novos_por_dia=_ler(
                env, VARIAVEL_DO_LIMITE_DE_NOVOS, LIMITE_DE_NOVOS_PADRAO, _inteiro_nao_negativo
            ),
            fuso=_ler(env, VARIAVEL_DO_FUSO, FUSO_PADRAO, _fuso),
            virada_do_dia=_ler(env, VARIAVEL_DA_VIRADA_DO_DIA, VIRADA_DO_DIA_PADRAO, _hora),
            retencao_desejada=_ler(env, VARIAVEL_DA_RETENCAO, RETENCAO_DESEJADA_PADRAO, _retencao),
            pasta_do_front=_ler(env, VARIAVEL_DA_PASTA_DO_FRONT, PASTA_DO_FRONT_PADRAO, Path),
        )


def _ler[T](env: Mapping[str, str], variavel: str, padrao: T, converter: Callable[[str], T]) -> T:
    texto = env.get(variavel)
    if texto is None or not texto.strip():
        return padrao
    try:
        return converter(texto.strip())
    except ValueError as erro:
        raise ConfiguracaoInvalida(f"{variavel}={texto!r}: {erro}") from erro


def _inteiro_nao_negativo(texto: str) -> int:
    valor = int(texto)
    if valor < 0:
        raise ValueError("o limite de cards novos não pode ser negativo.")
    return valor


def _fuso(texto: str) -> str:
    try:
        ZoneInfo(texto)
    except (ZoneInfoNotFoundError, ValueError) as erro:
        raise ValueError("fuso horário desconhecido (ex.: America/Sao_Paulo).") from erro
    return texto


def _hora(texto: str) -> time:
    try:
        valor = time.fromisoformat(texto)
    except ValueError as erro:
        raise ValueError("use a hora no formato HH:MM (ex.: 03:00).") from erro
    if valor.tzinfo is not None:
        raise ValueError("a hora de virada do dia não leva fuso próprio.")
    return valor


def _retencao(texto: str) -> float:
    valor = float(texto.replace(",", "."))
    if not 0.0 < valor < 1.0:
        raise ValueError("a retenção desejada fica entre 0 e 1 (ex.: 0.9 para 90%).")
    return valor
