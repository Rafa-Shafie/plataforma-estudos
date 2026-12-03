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
    assert configuracao.limite_de_novos_por_dia == 10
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

    assert configuracao.limite_de_novos_por_dia == 20
    assert configuracao.fuso == "UTC"
    assert configuracao.virada_do_dia == time(4, 30)
    assert configuracao.retencao_desejada == 0.85


def test_variavel_vazia_conta_como_nao_definida() -> None:
    configuracao = Configuracao.do_ambiente(
        {"ESTUDOS_BANCO_URL": URL, "ESTUDOS_LIMITE_DE_NOVOS": " "}
    )

    assert configuracao.limite_de_novos_por_dia == 10


def test_parametros_de_revisao_trazem_o_fuso_e_a_virada() -> None:
    parametros = Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL}).parametros_de_revisao()

    assert parametros.limite_de_novos_por_dia == 10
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
