"""Contrato do repositório do lembrete (ADR 0055): o fake e o Postgres iguais."""

from __future__ import annotations

import base64
from datetime import date, timedelta

from estudos.pratica.aplicacao.portas import RepositorioDeLembrete
from estudos.pratica.dominio.lembrete import InscricaoDeAviso, Lembrete
from tests.pratica.contrato_repositorios import BASE


def _base64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def inscricao(nome: str = "iphone") -> InscricaoDeAviso:
    """Um aparelho inventado, no formato que o navegador entrega."""
    return InscricaoDeAviso(
        endereco=f"https://web.push.apple.com/{nome}",
        chave_publica=_base64(b"\x04" + bytes(64)),
        segredo=_base64(bytes(16)),
    )


class ContratoDoLembrete:
    def test_sem_nada_guardado_vale_o_padrao(self, lembretes: RepositorioDeLembrete) -> None:
        assert lembretes.obter() == Lembrete(hora=20, ultimo_dia=None)
        assert lembretes.inscricoes() == ()

    def test_guarda_a_hora_e_o_ultimo_dia(self, lembretes: RepositorioDeLembrete) -> None:
        lembretes.salvar(Lembrete(hora=7))
        lembretes.salvar(Lembrete(hora=7, ultimo_dia=date(2026, 12, 2)))

        assert lembretes.obter() == Lembrete(hora=7, ultimo_dia=date(2026, 12, 2))

    def test_ligar_de_novo_o_mesmo_aparelho_nao_duplica(
        self, lembretes: RepositorioDeLembrete
    ) -> None:
        lembretes.guardar_inscricao(inscricao(), em=BASE)
        lembretes.guardar_inscricao(inscricao(), em=BASE + timedelta(days=1))

        assert lembretes.inscricoes() == (inscricao(),)

    def test_devolve_da_mais_antiga_para_a_mais_nova_e_remove_uma(
        self, lembretes: RepositorioDeLembrete
    ) -> None:
        lembretes.guardar_inscricao(inscricao("novo"), em=BASE + timedelta(days=1))
        lembretes.guardar_inscricao(inscricao("velho"), em=BASE)

        assert lembretes.inscricoes() == (inscricao("velho"), inscricao("novo"))

        lembretes.remover_inscricao(inscricao("velho").endereco)
        lembretes.remover_inscricao("https://web.push.apple.com/nunca-existiu")

        assert lembretes.inscricoes() == (inscricao("novo"),)
