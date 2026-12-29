"""Em produção, a própria API entrega a PWA compilada na raiz (ADR 0017 e ADR 0024)."""

from __future__ import annotations

from pathlib import Path

from estudos.plataforma.api import criar_app
from estudos.plataforma.configuracao import PASTA_DO_FRONT_PADRAO, Configuracao
from tests.plataforma.api_em_memoria import AplicacaoEmMemoria, cliente_local

URL = "postgresql+psycopg://estudos:estudos@127.0.0.1:5432/estudos"


def _pwa(pasta: Path) -> Path:
    (pasta / "assets").mkdir()
    (pasta / "index.html").write_text("<!doctype html><title>PWA</title>", encoding="utf-8")
    (pasta / "assets" / "app.js").write_text("console.log('pwa')", encoding="utf-8")
    return pasta


def test_com_a_pwa_compilada_a_raiz_entrega_o_app(tmp_path: Path) -> None:
    cliente = cliente_local(
        criar_app(AplicacaoEmMemoria().transacao, pasta_do_front=_pwa(tmp_path))
    )

    raiz = cliente.get("/")
    script = cliente.get("/assets/app.js")

    assert raiz.status_code == 200
    assert "<title>PWA</title>" in raiz.text
    assert script.status_code == 200
    # O navegador só executa módulos servidos como JavaScript.
    assert "javascript" in script.headers["content-type"]


def test_so_o_que_tem_hash_no_nome_pode_ficar_guardado(tmp_path: Path) -> None:
    pasta = _pwa(tmp_path)
    (pasta / "sw.js").write_text("// service worker", encoding="utf-8")
    cliente = cliente_local(criar_app(AplicacaoEmMemoria().transacao, pasta_do_front=pasta))

    # Sem isto, o Cloudflare guarda o sw.js por 2 horas e o app antigo continua no navegador.
    for caminho in ("/", "/index.html", "/sw.js"):
        assert cliente.get(caminho).headers["cache-control"] == "private, no-cache", caminho
    assert "cache-control" not in cliente.get("/assets/app.js").headers


def test_a_api_continua_respondendo_com_a_pwa_montada(tmp_path: Path) -> None:
    cliente = cliente_local(
        criar_app(AplicacaoEmMemoria().transacao, pasta_do_front=_pwa(tmp_path))
    )

    assert cliente.get("/api/saude").json() == {"status": "ok"}
    assert cliente.get("/api/sessao").status_code == 200


def test_sem_a_pwa_compilada_a_api_sobe_mesmo_assim(tmp_path: Path) -> None:
    cliente = cliente_local(criar_app(AplicacaoEmMemoria().transacao, pasta_do_front=tmp_path))

    assert cliente.get("/").status_code == 404
    assert cliente.get("/api/saude").status_code == 200


def test_a_pasta_padrao_e_o_web_dist_do_projeto_e_pode_ser_trocada() -> None:
    padrao = Configuracao.do_ambiente({"ESTUDOS_BANCO_URL": URL})
    trocada = Configuracao.do_ambiente(
        {"ESTUDOS_BANCO_URL": URL, "ESTUDOS_PASTA_DO_FRONT": "C:/outro/lugar"}
    )

    assert padrao.pasta_do_front == PASTA_DO_FRONT_PADRAO
    assert PASTA_DO_FRONT_PADRAO.parts[-2:] == ("web", "dist")
    assert (PASTA_DO_FRONT_PADRAO.parent / "package.json").is_file()
    assert trocada.pasta_do_front == Path("C:/outro/lugar")
