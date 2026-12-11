"""As conferências da aprovação automática (ADR 0042): o que segura um card, sem LLM."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from estudos.compartilhado.texto import mais_parecido, palavras, semelhanca
from estudos.pratica.dominio.politica_de_aprovacao import (
    SEMELHANCA_QUE_SEGURA_A_FRENTE,
)


@pytest.mark.parametrize(
    ("um", "outro"),
    [
        ("O que é um heap?", "o que é uma HEAP"),
        ("Árvores binárias", "Árvore binária"),
        ("Qual a complexidade de busca?", "Complexidade de busca?"),
        ("Árvore binária de busca", "Busca em árvore binária"),
    ],
)
def test_a_mesma_pergunta_dita_de_outro_jeito(um: str, outro: str) -> None:
    assert semelhanca(um, outro) >= SEMELHANCA_QUE_SEGURA_A_FRENTE


@pytest.mark.parametrize(
    ("um", "outro"),
    [
        ("Custo de inserir no heap?", "Custo de remover no heap?"),
        ("Quando usar heap?", "Quando não usar heap?"),
        ("Ordenação com memória extra?", "Ordenação sem memória extra?"),
        ("O que faz o operador ==?", "O que faz o operador !=?"),
        ("O que é uma árvore B?", "O que é uma árvore B+?"),
        ("O que faz x = y?", "O que faz x ≠ y?"),
        ("Para que serve C?", "Para que serve C#?"),
        ("O que é uma fila?", "O que é uma pilha?"),
    ],
)
def test_perguntas_diferentes_nao_se_confundem(um: str, outro: str) -> None:
    assert semelhanca(um, outro) < SEMELHANCA_QUE_SEGURA_A_FRENTE


@given(st.text(), st.text())
def test_a_semelhanca_vai_de_zero_a_um_e_nao_depende_da_ordem(um: str, outro: str) -> None:
    assert 0.0 <= semelhanca(um, outro) <= 1.0
    assert semelhanca(um, outro) == semelhanca(outro, um)
    assert semelhanca(um, um) == 1.0


def test_texto_sem_palavra_que_pese_so_e_igual_a_ele_mesmo() -> None:
    assert palavras("O que é?") == frozenset()
    assert semelhanca("O que é?", "o  que é?") == 1.0
    assert semelhanca("O que é?", "Qual é?") == 0.0


def test_o_mais_parecido_ganha_e_sem_chegar_ao_limite_nao_ha() -> None:
    outros = ["Custo de remover no heap?", "Custo de inserir em um heap?"]

    assert mais_parecido("Custo de inserir no heap?", outros, a_partir_de=0.8) == outros[1]
    assert mais_parecido("O que é uma fila?", outros, a_partir_de=0.8) is None
