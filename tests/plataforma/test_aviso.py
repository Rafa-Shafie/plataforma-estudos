"""O sinal de vida para o healthchecks.io (ADR 0041, item 6): avisar sem nunca atrapalhar."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from estudos.plataforma.aviso import (
    PRONTIDAO_DO_TUNEL,
    SAUDE_DA_API,
    VARIAVEL_DO_AVISO_DA_COPIA,
    AvisoInvalido,
    conferir_o_servidor,
    endereco_do_aviso,
    enviar_sinal,
)

ENDERECO = "https://hc-ping.com/00000000-0000-0000-0000-000000000000"


class Rede:
    """Um abridor escrito à mão: guarda o que foi chamado e responde o que se combinou."""

    def __init__(self, respostas: dict[str, int | type[OSError]]) -> None:
        self._respostas = respostas
        self.chamados: list[str] = []

    def __call__(self, endereco: str, segundos: float) -> int:
        self.chamados.append(endereco)
        resposta = self._respostas.get(endereco, 200)
        if isinstance(resposta, type):
            raise resposta("sem rede")
        return resposta


def test_sem_a_variavel_nao_ha_aviso() -> None:
    assert endereco_do_aviso({}, VARIAVEL_DO_AVISO_DA_COPIA) is None
    assert endereco_do_aviso({VARIAVEL_DO_AVISO_DA_COPIA: "  "}, VARIAVEL_DO_AVISO_DA_COPIA) is None


def test_o_endereco_do_aviso_vem_sem_a_barra_do_fim() -> None:
    configuracao = {VARIAVEL_DO_AVISO_DA_COPIA: f"{ENDERECO}/"}

    assert endereco_do_aviso(configuracao, VARIAVEL_DO_AVISO_DA_COPIA) == ENDERECO


def test_endereco_de_outro_servico_e_recusado_sem_repetir_o_valor() -> None:
    configuracao = {VARIAVEL_DO_AVISO_DA_COPIA: "https://outro.exemplo/segredo-123"}

    with pytest.raises(AvisoInvalido) as erro:
        endereco_do_aviso(configuracao, VARIAVEL_DO_AVISO_DA_COPIA)

    assert "segredo-123" not in str(erro.value)


def test_o_sinal_de_vida_chama_o_endereco() -> None:
    rede = Rede({})

    assert enviar_sinal(ENDERECO, abrir=rede) is True
    assert rede.chamados == [ENDERECO]


def test_o_sinal_de_falha_vai_para_o_endereco_de_falha() -> None:
    rede = Rede({})

    assert enviar_sinal(ENDERECO, falhou=True, abrir=rede) is True
    assert rede.chamados == [f"{ENDERECO}/fail"]


def test_sem_internet_o_sinal_nao_levanta_erro() -> None:
    rede = Rede({ENDERECO: OSError})

    assert enviar_sinal(ENDERECO, abrir=rede) is False


def test_resposta_que_nao_e_200_conta_como_nao_recebido() -> None:
    rede = Rede({ENDERECO: 404})

    assert enviar_sinal(ENDERECO, abrir=rede) is False


def test_servidor_e_tunel_de_pe_nao_tem_problema() -> None:
    assert conferir_o_servidor(Rede({})) == []


def test_servidor_fora_do_ar_e_dito() -> None:
    rede = Rede({SAUDE_DA_API: OSError})

    assert conferir_o_servidor(rede) == ["servidor: não respondeu"]


def test_tunel_sem_conexao_e_dito() -> None:
    rede = Rede({PRONTIDAO_DO_TUNEL: 503})

    assert conferir_o_servidor(rede) == ["túnel: respondeu 503"]


def test_os_dois_problemas_aparecem_juntos() -> None:
    rede = Rede({SAUDE_DA_API: 500, PRONTIDAO_DO_TUNEL: OSError})

    assert conferir_o_servidor(rede) == ["servidor: respondeu 500", "túnel: não respondeu"]


class Sinais:
    """Um `enviar_sinal` escrito à mão: guarda o que seria enviado."""

    def __init__(self) -> None:
        self.vistos: list[tuple[str, bool]] = []

    def __call__(self, endereco: str, falhou: bool = False) -> bool:
        self.vistos.append((endereco, falhou))
        return True


def _script(nome: str) -> ModuleType:
    caminho = Path(__file__).resolve().parents[2] / "scripts" / f"{nome}.py"
    spec = importlib.util.spec_from_file_location(nome, caminho)
    assert spec is not None
    assert spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _ambiente(pasta: Path, linhas: str) -> Path:
    arquivo = pasta / "ambiente.env"
    arquivo.write_text(linhas, encoding="utf-8")
    return arquivo


def test_o_script_manda_o_sinal_quando_esta_tudo_certo(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    avisar = _script("avisar")
    rede = Rede({})
    monkeypatch.setattr(avisar, "conferir_o_servidor", lambda: conferir_o_servidor(rede))
    monkeypatch.setattr(
        avisar, "enviar_sinal", lambda e, falhou: enviar_sinal(e, falhou=falhou, abrir=rede)
    )
    arquivo = _ambiente(tmp_path, f"ESTUDOS_AVISO_SERVIDOR_URL={ENDERECO}\n")

    codigo = avisar.main(["--ambiente", str(arquivo)])

    assert codigo == 0
    assert rede.chamados[-1] == ENDERECO


def test_o_script_manda_a_falha_quando_algo_caiu_e_registra_so_o_problema(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    avisar = _script("avisar")
    rede = Rede({SAUDE_DA_API: OSError})
    monkeypatch.setattr(avisar, "conferir_o_servidor", lambda: conferir_o_servidor(rede))
    monkeypatch.setattr(
        avisar, "enviar_sinal", lambda e, falhou: enviar_sinal(e, falhou=falhou, abrir=rede)
    )
    arquivo = _ambiente(tmp_path, f"ESTUDOS_AVISO_SERVIDOR_URL={ENDERECO}\n")

    codigo = avisar.main(["--ambiente", str(arquivo)])

    assert codigo == 1
    assert rede.chamados[-1] == f"{ENDERECO}/fail"
    texto = caplog.text
    assert "servidor: não respondeu" in texto
    assert "hc-ping" not in texto


def test_o_script_sem_endereco_configurado_nao_chama_ninguem(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    avisar = _script("avisar")
    rede = Rede({})
    monkeypatch.setattr(avisar, "conferir_o_servidor", lambda: conferir_o_servidor(rede))
    arquivo = _ambiente(tmp_path, "ESTUDOS_FUSO=America/Sao_Paulo\n")

    assert avisar.main(["--ambiente", str(arquivo)]) == 0
    assert rede.chamados == []


def test_copia_que_falha_manda_o_sinal_de_falha(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    copiar = _script("copiar")
    enviados = Sinais()
    monkeypatch.setattr(copiar, "enviar_sinal", enviados)
    # Sem a configuração do R2 a cópia não começa: o aviso de falha precisa sair mesmo assim.
    arquivo = _ambiente(tmp_path, f"ESTUDOS_AVISO_COPIA_URL={ENDERECO}\n")

    codigo = copiar.main(["fazer", "--ambiente", str(arquivo)])

    assert codigo == 1
    assert enviados.vistos == [(ENDERECO, True)]


def test_aviso_da_copia_mal_configurado_nao_impede_a_copia(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    copiar = _script("copiar")
    enviados = Sinais()
    monkeypatch.setattr(copiar, "enviar_sinal", enviados)
    arquivo = _ambiente(tmp_path, "ESTUDOS_AVISO_COPIA_URL=https://outro.exemplo/x\n")

    copiar.main(["fazer", "--ambiente", str(arquivo)])

    assert enviados.vistos == []
