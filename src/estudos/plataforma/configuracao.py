"""Configuração do Rafael, lida das variáveis de ambiente (ADR 0016 e ADR 0023).

Os padrões são os valores decididos nas ADRs 0018 e 0021. Só a URL do banco é obrigatória.
O login do Cloudflare Access (ADR 0028) é opcional: sem ele, nada que venha de fora entra.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from estudos.plataforma.persistencia.sessao import VARIAVEL_DA_URL, BancoNaoConfigurado
from estudos.pratica.dominio.parametros import ParametrosDeRevisao

# O nome da variável é o antigo, para não quebrar a configuração (ADR 0048).
VARIAVEL_DA_META_DE_NOVOS = "ESTUDOS_LIMITE_DE_NOVOS"
VARIAVEL_DO_FUSO = "ESTUDOS_FUSO"
VARIAVEL_DA_VIRADA_DO_DIA = "ESTUDOS_VIRADA_DO_DIA"
VARIAVEL_DA_RETENCAO = "ESTUDOS_RETENCAO_DESEJADA"
VARIAVEL_DA_PASTA_DO_FRONT = "ESTUDOS_PASTA_DO_FRONT"
# A chave do servidor para os avisos (ADR 0055). É segredo: nunca vai para mensagem de erro.
VARIAVEL_DA_CHAVE_DO_LEMBRETE = "ESTUDOS_LEMBRETE_CHAVE"
VARIAVEL_DA_EQUIPE_DO_ACCESS = "ESTUDOS_ACCESS_EQUIPE"
VARIAVEL_DO_ENDERECO_DA_PWA = "ESTUDOS_ACCESS_PWA_ENDERECO"
VARIAVEL_DO_AUD_DA_PWA = "ESTUDOS_ACCESS_PWA_AUD"
VARIAVEL_DO_ENDERECO_DO_MCP = "ESTUDOS_ACCESS_MCP_ENDERECO"
VARIAVEL_DO_AUD_DO_MCP = "ESTUDOS_ACCESS_MCP_AUD"
# A porta das rotinas (ADR 0065): opcional, e à parte das cinco que valem juntas.
VARIAVEL_DO_ENDERECO_DAS_ROTINAS = "ESTUDOS_ACCESS_ROTINAS_ENDERECO"
VARIAVEL_DO_AUD_DAS_ROTINAS = "ESTUDOS_ACCESS_ROTINAS_AUD"
# A porta do Painel (ADR 0066): opcional. O endereço é o da PWA; o AUD é só dela.
VARIAVEL_DO_AUD_DO_PAINEL = "ESTUDOS_ACCESS_PAINEL_AUD"
# "sim" quando o servidor roda fora do notebook (ADR 0065).
VARIAVEL_DA_NUVEM = "ESTUDOS_NUVEM"
VARIAVEIS_DO_ACCESS = (
    VARIAVEL_DA_EQUIPE_DO_ACCESS,
    VARIAVEL_DO_ENDERECO_DA_PWA,
    VARIAVEL_DO_AUD_DA_PWA,
    VARIAVEL_DO_ENDERECO_DO_MCP,
    VARIAVEL_DO_AUD_DO_MCP,
)

META_DE_NOVOS_PADRAO = 10
FUSO_PADRAO = "America/Sao_Paulo"
VIRADA_DO_DIA_PADRAO = time(3, 0)
RETENCAO_DESEJADA_PADRAO = 0.9
# A PWA compilada (`npm run build` em web/). Se a pasta não existir, a API sobe sem ela.
PASTA_DO_FRONT_PADRAO = Path(__file__).resolve().parents[3] / "web" / "dist"


class ConfiguracaoInvalida(RuntimeError):
    """Uma variável de ambiente tem um valor que não faz sentido."""


@dataclass(frozen=True)
class AplicacaoDoAccess:
    """Uma aplicação do Access: o endereço público dela e a marca (AUD) que ela assina."""

    endereco: str
    aud: str


@dataclass(frozen=True)
class ConfiguracaoDoAccess:
    equipe: str
    pwa: AplicacaoDoAccess
    mcp: AplicacaoDoAccess
    rotinas: AplicacaoDoAccess | None = None
    painel: AplicacaoDoAccess | None = None

    @property
    def emissor(self) -> str:
        return f"https://{self.equipe}"

    @property
    def url_das_chaves(self) -> str:
        return f"{self.emissor}/cdn-cgi/access/certs"


@dataclass(frozen=True)
class Configuracao:
    banco_url: str
    meta_de_novos_por_dia: int = META_DE_NOVOS_PADRAO
    fuso: str = FUSO_PADRAO
    virada_do_dia: time = VIRADA_DO_DIA_PADRAO
    retencao_desejada: float = RETENCAO_DESEJADA_PADRAO
    pasta_do_front: Path = PASTA_DO_FRONT_PADRAO
    access: ConfiguracaoDoAccess | None = None
    chave_do_lembrete: str | None = None
    na_nuvem: bool = False

    @property
    def contato_do_lembrete(self) -> str | None:
        """Vai ao serviço de avisos como contato do servidor: o endereço da própria PWA."""
        return None if self.access is None else f"https://{self.access.pwa.endereco}"

    def parametros_de_revisao(self) -> ParametrosDeRevisao:
        return ParametrosDeRevisao(
            meta_de_novos_por_dia=self.meta_de_novos_por_dia,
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
        access = _access(env)
        na_nuvem = _ler(env, VARIAVEL_DA_NUVEM, False, _sim_ou_nao)
        if na_nuvem and access is None:
            raise ConfiguracaoInvalida(
                f"{VARIAVEL_DA_NUVEM}=sim precisa do login do Access: na nuvem não existe "
                "pedido local, e sem o login ninguém entraria (ADR 0065)."
            )
        return cls(
            banco_url=banco_url,
            meta_de_novos_por_dia=_ler(
                env, VARIAVEL_DA_META_DE_NOVOS, META_DE_NOVOS_PADRAO, _inteiro_nao_negativo
            ),
            fuso=_ler(env, VARIAVEL_DO_FUSO, FUSO_PADRAO, _fuso),
            virada_do_dia=_ler(env, VARIAVEL_DA_VIRADA_DO_DIA, VIRADA_DO_DIA_PADRAO, _hora),
            retencao_desejada=_ler(env, VARIAVEL_DA_RETENCAO, RETENCAO_DESEJADA_PADRAO, _retencao),
            pasta_do_front=_ler(env, VARIAVEL_DA_PASTA_DO_FRONT, PASTA_DO_FRONT_PADRAO, Path),
            access=access,
            chave_do_lembrete=env.get(VARIAVEL_DA_CHAVE_DO_LEMBRETE, "").strip() or None,
            na_nuvem=na_nuvem,
        )


def _ler[T](env: Mapping[str, str], variavel: str, padrao: T, converter: Callable[[str], T]) -> T:
    texto = env.get(variavel)
    if texto is None or not texto.strip():
        return padrao
    try:
        return converter(texto.strip())
    except ValueError as erro:
        raise ConfiguracaoInvalida(f"{variavel}={texto!r}: {erro}") from erro


def _access(env: Mapping[str, str]) -> ConfiguracaoDoAccess | None:
    """As cinco variáveis do Access, ou nenhuma: pela metade é sempre engano."""
    faltando = [nome for nome in VARIAVEIS_DO_ACCESS if not env.get(nome, "").strip()]
    if len(faltando) == len(VARIAVEIS_DO_ACCESS):
        return None
    if faltando:
        raise ConfiguracaoInvalida(
            f"Login do Access pela metade: defina também {', '.join(faltando)}."
        )
    pwa = AplicacaoDoAccess(
        endereco=_ler(env, VARIAVEL_DO_ENDERECO_DA_PWA, "", _endereco_publico),
        aud=env[VARIAVEL_DO_AUD_DA_PWA].strip(),
    )
    mcp = AplicacaoDoAccess(
        endereco=_ler(env, VARIAVEL_DO_ENDERECO_DO_MCP, "", _endereco_publico),
        aud=env[VARIAVEL_DO_AUD_DO_MCP].strip(),
    )
    if pwa.endereco == mcp.endereco or pwa.aud == mcp.aud:
        raise ConfiguracaoInvalida(
            "A PWA e o MCP precisam de endereços e AUDs diferentes: com os mesmos, o login "
            "do ChatGPT e do Claude abriria a aprovação (ADR 0028)."
        )
    rotinas = _rotinas(env)
    if rotinas is not None and (
        rotinas.endereco in (pwa.endereco, mcp.endereco) or rotinas.aud in (pwa.aud, mcp.aud)
    ):
        raise ConfiguracaoInvalida(
            "As rotinas precisam de endereço e AUD só delas: com os da PWA, a credencial da "
            "máquina abriria a aprovação (ADR 0065)."
        )
    painel = _painel(env, pwa, mcp, rotinas)
    equipe = _ler(env, VARIAVEL_DA_EQUIPE_DO_ACCESS, "", _equipe_do_access)
    return ConfiguracaoDoAccess(equipe=equipe, pwa=pwa, mcp=mcp, rotinas=rotinas, painel=painel)


def _painel(
    env: Mapping[str, str],
    pwa: AplicacaoDoAccess,
    mcp: AplicacaoDoAccess,
    rotinas: AplicacaoDoAccess | None,
) -> AplicacaoDoAccess | None:
    aud = env.get(VARIAVEL_DO_AUD_DO_PAINEL, "").strip()
    if not aud:
        return None
    if aud in (pwa.aud, mcp.aud) or (rotinas is not None and aud == rotinas.aud):
        raise ConfiguracaoInvalida(
            "O Painel precisa de um AUD só dele: com o de outra porta, a credencial dele "
            "abriria mais do que a contagem (ADR 0066)."
        )
    return AplicacaoDoAccess(endereco=pwa.endereco, aud=aud)


def _rotinas(env: Mapping[str, str]) -> AplicacaoDoAccess | None:
    endereco = _ler(env, VARIAVEL_DO_ENDERECO_DAS_ROTINAS, "", _endereco_publico)
    aud = env.get(VARIAVEL_DO_AUD_DAS_ROTINAS, "").strip()
    if not endereco and not aud:
        return None
    if not endereco or not aud:
        raise ConfiguracaoInvalida(
            f"Porta das rotinas pela metade: defina {VARIAVEL_DO_ENDERECO_DAS_ROTINAS} e "
            f"{VARIAVEL_DO_AUD_DAS_ROTINAS}."
        )
    return AplicacaoDoAccess(endereco=endereco, aud=aud)


def _sim_ou_nao(texto: str) -> bool:
    respostas = {"sim": True, "nao": False, "não": False}
    if texto.lower() not in respostas:
        raise ValueError("use sim ou nao.")
    return respostas[texto.lower()]


def _sem_https(texto: str) -> str:
    return texto.lower().removeprefix("https://").rstrip("/")


def _equipe_do_access(texto: str) -> str:
    equipe = _sem_https(texto)
    if not re.fullmatch(r"[a-z0-9-]+\.cloudflareaccess\.com", equipe):
        raise ValueError("use o domínio da equipe (ex.: minha-equipe.cloudflareaccess.com).")
    return equipe


def _endereco_publico(texto: str) -> str:
    endereco = _sem_https(texto)
    # Termina em letras: assim um IP (como 127.0.0.1) não passa por endereço público.
    if not re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}", endereco):
        raise ValueError("use só o nome do endereço público (ex.: estudos.exemplo.com).")
    return endereco


def _inteiro_nao_negativo(texto: str) -> int:
    valor = int(texto)
    if valor < 0:
        raise ValueError("a meta de cards novos não pode ser negativa.")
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
