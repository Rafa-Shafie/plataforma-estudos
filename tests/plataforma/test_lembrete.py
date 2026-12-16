"""O lembrete pela API: a PWA liga e a tarefa agendada envia (ADR 0055)."""

from __future__ import annotations

import base64
from pathlib import Path

import anyio
import pytest
from mcp import Client
from scripts.criar_chave_do_lembrete import main as criar_chave

from estudos.plataforma.arquivo_de_ambiente import ler_arquivo_de_ambiente
from estudos.plataforma.composicao import _enviador
from estudos.plataforma.configuracao import Configuracao
from estudos.plataforma.lembrador import LembreteFalhou, pedir_o_envio
from estudos.plataforma.relogio_e_ids import RelogioDoSistema
from estudos.plataforma.servidor_mcp import criar_servidor_mcp
from estudos.pratica.adaptadores.saida.web_push import EnviadorWebPush, SemEnvio
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria

ROTA = "/api/lembrete"
APARELHO = {
    "endereco": "https://web.push.apple.com/um-aparelho",
    "chave_publica": base64.urlsafe_b64encode(b"\x04" + bytes(64)).decode().rstrip("="),
    "segredo": base64.urlsafe_b64encode(bytes(16)).decode().rstrip("="),
}
BANCO = {"ESTUDOS_BANCO_URL": "postgresql+psycopg://u:s@localhost/b"}
ACCESS = {
    "ESTUDOS_ACCESS_EQUIPE": "equipe.cloudflareaccess.com",
    "ESTUDOS_ACCESS_PWA_ENDERECO": "estudos.exemplo.com",
    "ESTUDOS_ACCESS_PWA_AUD": "aud-pwa",
    "ESTUDOS_ACCESS_MCP_ENDERECO": "mcp.exemplo.com",
    "ESTUDOS_ACCESS_MCP_AUD": "aud-mcp",
}


def test_liga_o_aparelho_e_recebe_na_hora_escolhida() -> None:
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()
    conceito = api.post("/api/conceitos", json={"nome": "TCP"}).json()["id"]
    api.post(f"/api/conceitos/{conceito}/aprovar")
    card = api.post(
        f"/api/conceitos/{conceito}/cards", json={"cards": [{"frente": "f?", "verso": "v"}]}
    ).json()["ids"][0]
    assert api.post(f"/api/cards/{card}/aprovar").status_code == 204

    assert api.get(ROTA).json() == {
        "chave_publica": "chave-do-servidor",
        "hora": 20,
        "aparelhos": 0,
    }
    assert api.post(f"{ROTA}/aparelhos", json=APARELHO).status_code == 204
    assert api.post(f"{ROTA}/enviar").json()["resultado"] == "fora_de_hora"

    aplicacao.relogio.definir(aplicacao.relogio.agora().replace(hour=20))
    rodada = api.post(f"{ROTA}/enviar").json()

    assert rodada == {"resultado": "enviado", "aparelhos": 1, "cards": 1}
    assert api.get(ROTA).json()["aparelhos"] == 1
    [(_, aviso)] = aplicacao.enviador.enviados
    assert aviso.corpo == "1 card para revisar"


def test_muda_a_hora_testa_e_desliga() -> None:
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()
    api.post(f"{ROTA}/aparelhos", json=APARELHO)
    endereco = {"endereco": APARELHO["endereco"]}

    assert api.put(ROTA, json={"hora": 7}).status_code == 204
    assert api.get(ROTA).json()["hora"] == 7
    assert api.post(f"{ROTA}/aparelhos/testar", json=endereco).json() == {"entregue": True}
    assert api.post(f"{ROTA}/aparelhos/desligar", json=endereco).status_code == 204
    assert api.get(ROTA).json()["aparelhos"] == 0
    assert api.post(f"{ROTA}/aparelhos/testar", json=endereco).status_code == 404


def test_pedidos_errados_viram_erro_de_regra() -> None:
    aplicacao = AplicacaoEmMemoria()
    api = aplicacao.cliente()

    hora = api.put(ROTA, json={"hora": 24})
    estranho = api.post(f"{ROTA}/aparelhos", json={**APARELHO, "endereco": "https://exemplo.com/x"})
    aplicacao.enviador.chave_publica = None
    sem_servidor = api.post(f"{ROTA}/aparelhos", json=APARELHO)

    assert (hora.status_code, hora.json()["erro"]) == (422, "hora_do_lembrete_invalida")
    assert (estranho.status_code, estranho.json()["erro"]) == (422, "inscricao_invalida")
    assert (sem_servidor.status_code, sem_servidor.json()["erro"]) == (409, "lembrete_indisponivel")


def test_o_assistente_nao_tem_ferramenta_para_o_lembrete() -> None:
    async def nomes() -> list[str]:
        async with Client(criar_servidor_mcp(AplicacaoEmMemoria().transacao)) as cliente:
            return [t.name for t in (await cliente.list_tools()).tools]

    assert not [nome for nome in anyio.run(nomes) if "lembrete" in nome]


def test_so_ha_envio_com_a_chave_e_o_endereco_publico(tmp_path: Path) -> None:
    ambiente = tmp_path / "ambiente.env"
    ambiente.write_text("ESTUDOS_FUSO=America/Sao_Paulo", encoding="utf-8")
    assert criar_chave(["--ambiente", str(ambiente)]) == 0
    chave = ler_arquivo_de_ambiente(ambiente)["ESTUDOS_LEMBRETE_CHAVE"]

    completa = Configuracao.do_ambiente({**BANCO, **ACCESS, "ESTUDOS_LEMBRETE_CHAVE": chave})
    sem_access = Configuracao.do_ambiente({**BANCO, "ESTUDOS_LEMBRETE_CHAVE": chave})

    assert completa.contato_do_lembrete == "https://estudos.exemplo.com"
    assert isinstance(_enviador(completa, RelogioDoSistema()), EnviadorWebPush)
    assert isinstance(_enviador(sem_access, RelogioDoSistema()), SemEnvio)
    assert ler_arquivo_de_ambiente(ambiente)["ESTUDOS_FUSO"] == "America/Sao_Paulo"


def test_criar_a_chave_de_novo_nao_troca_nem_mostra(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ambiente = tmp_path / "ambiente.env"
    ambiente.write_text("", encoding="utf-8")
    criar_chave(["--ambiente", str(ambiente)])
    primeira = ambiente.read_text(encoding="utf-8")

    assert criar_chave(["--ambiente", str(ambiente)]) == 0

    assert ambiente.read_text(encoding="utf-8") == primeira
    assert primeira.split("=", 1)[1].strip() not in capsys.readouterr().out


def test_sem_servidor_a_rodada_avisa_que_falhou() -> None:
    # A porta 9 não tem ninguém ouvindo.
    with pytest.raises(LembreteFalhou):
        pedir_o_envio("http://127.0.0.1:9")
