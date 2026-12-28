"""Configuração lida das variáveis de ambiente: padrões das ADRs e mensagens claras (ADR 0023)."""

from __future__ import annotations

from datetime import time
from zoneinfo import ZoneInfo

import pytest

from estudos.plataforma.configuracao import Configuracao, ConfiguracaoInvalida
from estudos.plataforma.persistencia.sessao import BancoNaoConfigurado

URL = "postgresql+psycopg://estudos:estudos@localhost:5432/estudos"


def test_so_a_url_do_banco_e_obrigatoria_e_o_resto_usa_o_que_as_adrs_decidiram() -> None:
    configuracao = Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL})

    assert configuracao.banco_url == URL
    assert configuracao.meta_de_novos_por_dia == 10
    assert configuracao.fuso == "America/Sao_Paulo"
    assert configuracao.virada_do_dia == time(3, 0)
    assert configuracao.retencao_desejada == 0.9


def test_sem_a_url_do_banco_a_mensagem_diz_o_que_definir() -> None:
    with pytest.raises(BancoNaoConfigurado, match="ESTUDOS_BANCO_URL"):
        Configuracao.do_ambiente({})


def test_valores_do_ambiente_substituem_os_padroes() -> None:
    configuracao = Configuracao.do_ambiente(
        {
            "ESTUDOS_BANCO_URL": URL,
            "ESTUDOS_LIMITE_DE_NOVOS": "20",
            "ESTUDOS_FUSO": "UTC",
            "ESTUDOS_VIRADA_DO_DIA": "04:30",
            "ESTUDOS_RETENCAO_DESEJADA": "0,85",
        }
    )

    assert configuracao.meta_de_novos_por_dia == 20
    assert configuracao.fuso == "UTC"
    assert configuracao.virada_do_dia == time(4, 30)
    assert configuracao.retencao_desejada == 0.85


def test_variavel_vazia_conta_como_nao_definida() -> None:
    configuracao = Configuracao.do_ambiente(
        {"ESTUDOS_BANCO_URL": URL, "ESTUDOS_LIMITE_DE_NOVOS": " "}
    )

    assert configuracao.meta_de_novos_por_dia == 10


def test_parametros_de_revisao_trazem_o_fuso_e_a_virada() -> None:
    parametros = Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL}).parametros_de_revisao()

    assert parametros.meta_de_novos_por_dia == 10
    assert parametros.fuso == ZoneInfo("America/Sao_Paulo")
    assert parametros.virada_do_dia == time(3, 0)


@pytest.mark.parametrize(
    ("variavel", "valor"),
    [
        ("ESTUDOS_LIMITE_DE_NOVOS", "muitos"),
        ("ESTUDOS_LIMITE_DE_NOVOS", "-1"),
        ("ESTUDOS_FUSO", "Marte/Olimpo"),
        ("ESTUDOS_VIRADA_DO_DIA", "tres da manha"),
        ("ESTUDOS_VIRADA_DO_DIA", "03:00+02:00"),
        ("ESTUDOS_RETENCAO_DESEJADA", "90"),
        ("ESTUDOS_RETENCAO_DESEJADA", "0"),
        ("ESTUDOS_RETENCAO_DESEJADA", "alta"),
    ],
)
def test_valor_sem_sentido_e_recusado_dizendo_qual_variavel(variavel: str, valor: str) -> None:
    with pytest.raises(ConfiguracaoInvalida, match=variavel):
        Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL, variavel: valor})


ACCESS = {
    "ESTUDOS_BANCO_URL": URL,
    "ESTUDOS_ACCESS_EQUIPE": "equipe.cloudflareaccess.com",
    "ESTUDOS_ACCESS_PWA_ENDERECO": "estudos.exemplo.com",
    "ESTUDOS_ACCESS_PWA_AUD": "aud-da-pwa",
    "ESTUDOS_ACCESS_MCP_ENDERECO": "estudos-mcp.exemplo.com",
    "ESTUDOS_ACCESS_MCP_AUD": "aud-do-mcp",
}


def test_sem_nenhuma_variavel_do_access_o_login_fica_desligado() -> None:
    assert Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL}).access is None


def test_o_access_aceita_endereco_copiado_com_https_barra_e_maiusculas() -> None:
    access = Configuracao.do_ambiente(
        {
            **ACCESS,
            "ESTUDOS_ACCESS_EQUIPE": "https://Equipe.cloudflareaccess.com/",
            "ESTUDOS_ACCESS_PWA_ENDERECO": " https://Estudos.Exemplo.com/ ",
        }
    ).access

    assert access is not None
    assert access.equipe == "equipe.cloudflareaccess.com"
    assert access.pwa.endereco == "estudos.exemplo.com"
    assert access.pwa.aud == "aud-da-pwa"
    assert access.mcp.endereco == "estudos-mcp.exemplo.com"
    assert access.mcp.aud == "aud-do-mcp"


@pytest.mark.parametrize("variavel", [nome for nome in ACCESS if "ACCESS" in nome])
def test_access_pela_metade_e_recusado_dizendo_o_que_falta(variavel: str) -> None:
    with pytest.raises(ConfiguracaoInvalida, match=variavel):
        Configuracao.do_ambiente({**ACCESS, variavel: ""})


@pytest.mark.parametrize(
    ("variavel", "valor"),
    [
        ("ESTUDOS_ACCESS_EQUIPE", "equipe"),
        ("ESTUDOS_ACCESS_EQUIPE", "equipe.exemplo.com"),
        ("ESTUDOS_ACCESS_PWA_ENDERECO", "127.0.0.1"),
        ("ESTUDOS_ACCESS_PWA_ENDERECO", "localhost"),
        ("ESTUDOS_ACCESS_PWA_ENDERECO", "estudos.exemplo.com:8000"),
        ("ESTUDOS_ACCESS_MCP_ENDERECO", "estudos-mcp.exemplo.com/mcp"),
    ],
)
def test_valor_do_access_sem_sentido_e_recusado(variavel: str, valor: str) -> None:
    with pytest.raises(ConfiguracaoInvalida, match=variavel):
        Configuracao.do_ambiente({**ACCESS, variavel: valor})


@pytest.mark.parametrize(
    ("variavel", "igual_a"),
    [
        ("ESTUDOS_ACCESS_MCP_AUD", "ESTUDOS_ACCESS_PWA_AUD"),
        ("ESTUDOS_ACCESS_MCP_ENDERECO", "ESTUDOS_ACCESS_PWA_ENDERECO"),
    ],
)
def test_a_pwa_e_o_mcp_nao_podem_dividir_o_mesmo_login(variavel: str, igual_a: str) -> None:
    with pytest.raises(ConfiguracaoInvalida, match="diferentes"):
        Configuracao.do_ambiente({**ACCESS, variavel: ACCESS[igual_a]})


# ------------------------------------------------------------------ na nuvem (ADR 0065)

ROTINAS = {
    "ESTUDOS_ACCESS_ROTINAS_ENDERECO": "estudos-rotinas.exemplo.com",
    "ESTUDOS_ACCESS_ROTINAS_AUD": "aud-das-rotinas",
}


def test_o_modo_nuvem_e_a_porta_das_rotinas_comecam_desligados() -> None:
    configuracao = Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL, **ACCESS})

    assert configuracao.na_nuvem is False
    assert configuracao.access is not None
    assert configuracao.access.rotinas is None


def test_na_nuvem_o_login_do_access_e_obrigatorio() -> None:
    nuvem = {"ESTUDOS_BANCO_URL": URL, "ESTUDOS_NUVEM": "sim"}

    with pytest.raises(ConfiguracaoInvalida, match="login do Access"):
        Configuracao.do_ambiente(nuvem)
    assert Configuracao.do_ambiente({**nuvem, **ACCESS}).na_nuvem is True


def test_resposta_que_nao_e_sim_nem_nao_e_recusada() -> None:
    with pytest.raises(ConfiguracaoInvalida, match="ESTUDOS_NUVEM"):
        Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL, **ACCESS, "ESTUDOS_NUVEM": "talvez"})


@pytest.mark.parametrize("falta", list(ROTINAS))
def test_porta_das_rotinas_pela_metade_e_recusada(falta: str) -> None:
    ambiente = {"ESTUDOS_BANCO_URL": URL, **ACCESS, **ROTINAS}
    del ambiente[falta]

    with pytest.raises(ConfiguracaoInvalida, match="pela metade"):
        Configuracao.do_ambiente(ambiente)


@pytest.mark.parametrize("porta", ["PWA", "MCP"])
@pytest.mark.parametrize("campo", ["ENDERECO", "AUD"])
def test_as_rotinas_nao_dividem_login_com_ninguem(porta: str, campo: str) -> None:
    ambiente = {"ESTUDOS_BANCO_URL": URL, **ACCESS, **ROTINAS}
    ambiente[f"ESTUDOS_ACCESS_ROTINAS_{campo}"] = ambiente[f"ESTUDOS_ACCESS_{porta}_{campo}"]

    with pytest.raises(ConfiguracaoInvalida, match="só delas"):
        Configuracao.do_ambiente(ambiente)


def test_o_painel_e_opcional_e_usa_o_endereco_da_pwa() -> None:
    sem = Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL, **ACCESS})
    com = Configuracao.do_ambiente(
        {"ESTUDOS_BANCO_URL": URL, **ACCESS, "ESTUDOS_ACCESS_PAINEL_AUD": "aud-do-painel"}
    )

    assert sem.access is not None
    assert sem.access.painel is None
    assert com.access is not None
    assert com.access.painel is not None
    assert com.access.painel.aud == "aud-do-painel"
    assert com.access.painel.endereco == com.access.pwa.endereco


@pytest.mark.parametrize("porta", ["PWA", "MCP"])
def test_o_painel_nao_divide_o_login_com_ninguem(porta: str) -> None:
    repetido = ACCESS[f"ESTUDOS_ACCESS_{porta}_AUD"]

    with pytest.raises(ConfiguracaoInvalida, match="AUD"):
        Configuracao.do_ambiente(
            {"ESTUDOS_BANCO_URL": URL, **ACCESS, "ESTUDOS_ACCESS_PAINEL_AUD": repetido}
        )
