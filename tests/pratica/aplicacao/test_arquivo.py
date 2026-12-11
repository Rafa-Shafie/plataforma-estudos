"""Arquivar uma área e trazê-la de volta (ADR 0045)."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.arquivo import ArquivarAreas, ConsultarArquivo, TrazerDeVolta
from estudos.pratica.aplicacao.decidir_conceito_com_cards import (
    AprovarConceitoComCards,
    DescartarConceitoComCards,
)
from estudos.pratica.aplicacao.erros import ConceitoComArquivados
from estudos.pratica.aplicacao.listar_propostas import ListarPropostas
from estudos.pratica.aplicacao.resumir_estudo import ResumirEstudo
from estudos.pratica.contratos.card import CardProposto, OrigemDoCard
from estudos.pratica.dominio.card import SituacaoDoCard
from tests.pratica.aplicacao.cenario import Cenario
from tests.pratica.contrato_repositorios import um_card

ARVORES = ConceitoId(UUID(int=601))
JAVA = ConceitoId(UUID(int=602))
HASH = ConceitoId(UUID(int=603))


def _cenario() -> Cenario:
    """Árvores: conceito proposto com um card proposto. Java: um ativo e um suspenso, numa
    área própria. Sem área: um ativo."""
    cenario = Cenario()
    cenario.conceitos.definir(ARVORES, SituacaoDeAprovacao.PROPOSTO, nome="BST", area="Árvores")
    cenario.conceitos.definir(JAVA, SituacaoDeAprovacao.APROVADO, nome="Stream", area="Java")
    cenario.conceitos.definir(HASH, SituacaoDeAprovacao.APROVADO, nome="Hash", area=None)
    for card in (
        um_card(1, conceito_id=ARVORES, situacao=SituacaoDoCard.PROPOSTO),
        um_card(2, conceito_id=JAVA),
        um_card(3, conceito_id=JAVA, situacao=SituacaoDoCard.SUSPENSO),
        um_card(4, conceito_id=HASH),
        um_card(5, conceito_id=HASH, situacao=SituacaoDoCard.DESCARTADO),
    ):
        cenario.cards.salvar(card)
    return cenario


def _arquivar(cenario: Cenario, *areas: str | None) -> list[int]:
    caso = ArquivarAreas(cards=cenario.cards, conceitos=cenario.conceitos, relogio=cenario.relogio)
    return sorted(card_id.int for card_id in caso.executar(areas=areas))


def _voltar(cenario: Cenario, *areas: str | None) -> list[int]:
    caso = TrazerDeVolta(cards=cenario.cards, conceitos=cenario.conceitos)
    return sorted(card_id.int for card_id in caso.executar(areas=areas))


def _painel(cenario: Cenario) -> tuple[list[tuple[str | None, int]], list[tuple[str | None, int]]]:
    painel = ConsultarArquivo(cards=cenario.cards, conceitos=cenario.conceitos).executar()
    return (
        [(a.area, a.cards) for a in painel.em_uso],
        [(a.area, a.cards) for a in painel.arquivadas],
    )


def _nomes_nas_propostas(cenario: Cenario) -> Sequence[str]:
    propostas = ListarPropostas(cards=cenario.cards, conceitos=cenario.conceitos).executar()
    return [p.nome for p in propostas]


def test_o_painel_conta_por_area_sem_os_descartados() -> None:
    assert _painel(_cenario()) == ([(None, 1), ("Árvores", 1), ("Java", 2)], [])


def test_arquivar_guarda_so_as_areas_escolhidas() -> None:
    cenario = _cenario()

    assert _arquivar(cenario, "Árvores", "Java") == [1, 2, 3]

    assert _painel(cenario) == ([(None, 1)], [("Árvores", 2 - 1), ("Java", 2)])
    assert _arquivar(cenario, "Java") == []


def test_sem_area_tambem_se_arquiva() -> None:
    cenario = _cenario()

    assert _arquivar(cenario, None) == [4]


def test_conceito_proposto_so_com_cards_guardados_sai_da_aba_aprovar_e_volta() -> None:
    cenario = _cenario()
    assert _nomes_nas_propostas(cenario) == ["BST"]

    _arquivar(cenario, "Árvores")
    assert _nomes_nas_propostas(cenario) == []

    assert _voltar(cenario, "Árvores") == [1]
    assert _nomes_nas_propostas(cenario) == ["BST"]


def test_card_novo_num_conceito_guardado_entra_normalmente() -> None:
    cenario = _cenario()
    _arquivar(cenario, "Árvores")

    cenario.propor_cards_sem_repetir().executar(
        conceito_id=ARVORES,
        cards=[
            CardProposto(frente="p1", verso="repetido do que está no Arquivo"),
            CardProposto(frente="O que é uma árvore balanceada?", verso="Alturas parecidas."),
        ],
        origem=OrigemDoCard.ASSISTENTE,
    )

    [proposta] = ListarPropostas(cards=cenario.cards, conceitos=cenario.conceitos).executar()
    assert [c.frente for c in proposta.cards] == ["O que é uma árvore balanceada?"]


def test_aprovar_o_conceito_nao_aprova_o_que_esta_guardado() -> None:
    cenario = _cenario()
    cenario.cards.salvar(um_card(6, conceito_id=ARVORES, situacao=SituacaoDoCard.PROPOSTO))
    guardado = cenario.cards.obter(um_card(1).id)
    assert guardado is not None
    guardado.arquivar(cenario.relogio.agora())
    cenario.cards.salvar(guardado)

    aprovados = AprovarConceitoComCards(
        cards=cenario.cards,
        conceitos=cenario.conceitos,
        comandos=cenario.conceitos,
        relogio=cenario.relogio,
    ).executar(conceito_id=ARVORES)

    assert [card_id.int for card_id in aprovados] == [6]


def test_nao_se_descarta_conceito_com_cards_no_arquivo() -> None:
    cenario = _cenario()
    _arquivar(cenario, "Árvores")

    with pytest.raises(ConceitoComArquivados):
        DescartarConceitoComCards(cards=cenario.cards, comandos=cenario.conceitos).executar(
            conceito_id=ARVORES
        )

    assert cenario.conceitos.situacao_do(ARVORES) is SituacaoDeAprovacao.PROPOSTO


def test_o_resumo_conta_o_arquivo_a_parte() -> None:
    cenario = _cenario()
    _arquivar(cenario, "Java")

    resumo = ResumirEstudo(
        cards=cenario.cards,
        revisoes=cenario.revisoes,
        conceitos=cenario.conceitos,
        relogio=cenario.relogio,
        parametros=cenario.parametros,
    ).executar()

    assert (resumo.cards.ativos, resumo.cards.suspensos, resumo.cards.arquivados) == (1, 0, 2)
