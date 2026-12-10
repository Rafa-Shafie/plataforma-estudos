"""O arquivo de configuração do notebook: `NOME=valor` por linha (ADR 0041)."""

from __future__ import annotations

from pathlib import Path

import pytest

from estudos.plataforma.arquivo_de_ambiente import (
    ArquivoDeAmbienteInvalido,
    aplicar_arquivo_de_ambiente,
    ler_arquivo_de_ambiente,
)


def _arquivo(pasta: Path, texto: str, *, codificacao: str = "utf-8") -> Path:
    caminho = pasta / "ambiente.env"
    caminho.write_text(texto, encoding=codificacao)
    return caminho


def test_cada_linha_vira_uma_variavel(tmp_path: Path) -> None:
    caminho = _arquivo(
        tmp_path,
        "ESTUDOS_BANCO_URL=postgresql+psycopg://u:s@host/banco?sslmode=require\n"
        "ESTUDOS_LIMITE_DE_NOVOS = 20\n",
    )

    assert ler_arquivo_de_ambiente(caminho) == {
        "ESTUDOS_BANCO_URL": "postgresql+psycopg://u:s@host/banco?sslmode=require",
        "ESTUDOS_LIMITE_DE_NOVOS": "20",
    }


def test_comentarios_linhas_em_branco_e_aspas(tmp_path: Path) -> None:
    caminho = _arquivo(
        tmp_path,
        "# configuração do notebook\n\nESTUDOS_FUSO=\"America/Sao_Paulo\"\nOUTRA='a b'\nVAZIA=\n",
    )

    assert ler_arquivo_de_ambiente(caminho) == {
        "ESTUDOS_FUSO": "America/Sao_Paulo",
        "OUTRA": "a b",
        "VAZIA": "",
    }


def test_o_marcador_que_o_bloco_de_notas_grava_no_comeco_e_aceito(tmp_path: Path) -> None:
    caminho = _arquivo(tmp_path, "ESTUDOS_FUSO=UTC\n", codificacao="utf-8-sig")

    assert ler_arquivo_de_ambiente(caminho) == {"ESTUDOS_FUSO": "UTC"}


@pytest.mark.parametrize("linha", ["sem igual", "1NOME=valor", "NOME COM ESPACO=valor", "=valor"])
def test_linha_fora_do_formato_diz_o_arquivo_e_a_linha(tmp_path: Path, linha: str) -> None:
    caminho = _arquivo(tmp_path, f"ESTUDOS_FUSO=UTC\n{linha}\n")

    with pytest.raises(ArquivoDeAmbienteInvalido, match=r"ambiente\.env, linha 2"):
        ler_arquivo_de_ambiente(caminho)


def test_a_mensagem_de_erro_nunca_repete_o_valor_da_linha(tmp_path: Path) -> None:
    caminho = _arquivo(tmp_path, "1SENHA=segredo-que-nao-pode-vazar\n")

    with pytest.raises(ArquivoDeAmbienteInvalido) as erro:
        ler_arquivo_de_ambiente(caminho)

    assert "segredo" not in str(erro.value)


def test_o_que_ja_esta_no_ambiente_vence_o_arquivo(tmp_path: Path) -> None:
    caminho = _arquivo(tmp_path, "A=do-arquivo\nB=do-arquivo\n")
    ambiente = {"A": "ja-definido"}

    aplicar_arquivo_de_ambiente(caminho, ambiente)

    assert ambiente == {"A": "ja-definido", "B": "do-arquivo"}
