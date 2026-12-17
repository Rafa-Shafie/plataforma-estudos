"""Os três tipos de conteúdo de card (ADR 0056)."""

from __future__ import annotations

import pytest

from estudos.pratica.dominio.conteudo import (
    MultiplaEscolha,
    PerguntaResposta,
    Termo,
    TipoDeCard,
    corrigido,
    montar_conteudo,
)
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido

ALTERNATIVAS = ["Árvore binária", "Fila", "Pilha"]


def _multipla(
    *,
    frente: str = "Qual estrutura tem a propriedade de heap?",
    verso: str = "A árvore binária completa com pai maior ou igual aos filhos.",
    alternativas: tuple[str, ...] = tuple(ALTERNATIVAS),
    correta: int = 0,
) -> MultiplaEscolha:
    return MultiplaEscolha(frente=frente, verso=verso, alternativas=alternativas, correta=correta)


def test_multipla_escolha_guarda_as_alternativas_e_a_certa() -> None:
    card = _multipla()

    assert card.tipo is TipoDeCard.MULTIPLA_ESCOLHA
    assert card.detalhes == {"alternativas": ALTERNATIVAS, "correta": 0}


@pytest.mark.parametrize("quantas", [0, 1, 2, 6])
def test_multipla_escolha_pede_de_3_a_5_alternativas(quantas: int) -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        _multipla(alternativas=tuple(f"alternativa {n}" for n in range(quantas)), correta=0)


@pytest.mark.parametrize("quantas", [3, 4, 5])
def test_multipla_escolha_aceita_de_3_a_5_alternativas(quantas: int) -> None:
    card = _multipla(alternativas=tuple(f"alternativa {n}" for n in range(quantas)))

    assert len(card.alternativas) == quantas


@pytest.mark.parametrize("correta", [-1, 3, 10])
def test_a_certa_precisa_estar_entre_as_alternativas(correta: int) -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        _multipla(correta=correta)


def test_alternativas_repetidas_ou_vazias_sao_recusadas() -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        _multipla(alternativas=("Fila", "  fila ", "Pilha"))
    with pytest.raises(ConteudoDeCardInvalido):
        _multipla(alternativas=("Fila", "   ", "Pilha"))


@pytest.mark.parametrize("campo", ["frente", "verso"])
def test_multipla_escolha_pede_enunciado_e_explicacao(campo: str) -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        MultiplaEscolha(
            frente="  " if campo == "frente" else "p",
            verso="  " if campo == "verso" else "r",
            alternativas=("a", "b", "c"),
            correta=0,
        )


def test_termo_tem_tres_camadas_e_todas_sao_obrigatorias() -> None:
    termo = Termo(
        frente="Idempotência",
        verso="Repetir não muda o resultado.",
        como_funciona="a",
        onde_aparece="b",
    )

    assert termo.tipo is TipoDeCard.TERMO
    assert termo.detalhes == {"como_funciona": "a", "onde_aparece": "b"}
    for faltando in ("frente", "verso", "como_funciona", "onde_aparece"):
        camadas = {"frente": "x", "verso": "x", "como_funciona": "x", "onde_aparece": "x"}
        camadas[faltando] = " "
        with pytest.raises(ConteudoDeCardInvalido):
            Termo(**camadas)


def test_montar_conteudo_escolhe_o_tipo_pelo_nome() -> None:
    assert isinstance(montar_conteudo("pergunta_resposta", frente="p", verso="r"), PerguntaResposta)
    assert montar_conteudo(
        "multipla_escolha",
        frente="p",
        verso="r",
        detalhes={"alternativas": ["a", "b", "c"], "correta": 2},
    ) == MultiplaEscolha(frente="p", verso="r", alternativas=("a", "b", "c"), correta=2)
    assert montar_conteudo(
        "termo", frente="p", verso="r", detalhes={"como_funciona": "c", "onde_aparece": "o"}
    ) == Termo(frente="p", verso="r", como_funciona="c", onde_aparece="o")


def test_montar_conteudo_recusa_tipo_desconhecido() -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        montar_conteudo("lacuna", frente="p", verso="r")


@pytest.mark.parametrize(
    "detalhes",
    [
        None,
        {},
        {"alternativas": "a,b,c", "correta": 0},
        {"alternativas": ["a", "b", 3], "correta": 0},
        {"alternativas": ["a", "b", "c"]},
        {"alternativas": ["a", "b", "c"], "correta": True},
        {"alternativas": ["a", "b", "c"], "correta": "0"},
    ],
)
def test_multipla_escolha_sem_os_campos_certos_e_recusada(
    detalhes: dict[str, object] | None,
) -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        montar_conteudo("multipla_escolha", frente="p", verso="r", detalhes=detalhes)


def test_termo_sem_as_camadas_e_recusado() -> None:
    with pytest.raises(ConteudoDeCardInvalido):
        montar_conteudo("termo", frente="p", verso="r", detalhes={"como_funciona": "c"})


def test_detalhes_que_o_tipo_nao_usa_sao_ignorados() -> None:
    card = montar_conteudo("pergunta_resposta", frente="p", verso="r", detalhes={"correta": 1})

    assert card.detalhes == {}


def test_corrigir_o_texto_mantem_o_tipo_e_os_campos_extras() -> None:
    novo = corrigido(_multipla(), frente="Outro enunciado?", verso="Outra explicação.")

    assert isinstance(novo, MultiplaEscolha)
    assert (novo.frente, novo.verso) == ("Outro enunciado?", "Outra explicação.")
    assert novo.alternativas == tuple(ALTERNATIVAS)
    assert novo.correta == 0


def test_corrigir_com_detalhes_troca_os_campos_extras_e_revalida() -> None:
    novo = corrigido(
        _multipla(),
        frente="p",
        verso="r",
        detalhes={"alternativas": ["x", "y", "z", "w"], "correta": 3},
    )

    assert isinstance(novo, MultiplaEscolha)
    assert novo.alternativas == ("x", "y", "z", "w")
    with pytest.raises(ConteudoDeCardInvalido):
        corrigido(
            _multipla(), frente="p", verso="r", detalhes={"alternativas": ["x"], "correta": 0}
        )
