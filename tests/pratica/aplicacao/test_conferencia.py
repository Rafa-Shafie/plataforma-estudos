"""A conferência por um segundo modelo (ADR 0046), com fakes."""

from __future__ import annotations

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.conferencia import ResultadoDoParecer
from estudos.pratica.contratos.card import CardId, CardProposto, CardsPropostos, OrigemDoCard
from estudos.pratica.dominio.card import Aprovador, Card, SituacaoDoCard
from estudos.pratica.dominio.conferencia import Veredito
from estudos.pratica.dominio.erros import ParecerInvalido
from tests.pratica.aplicacao.cenario import Cenario

PROPOSTO = SituacaoDeAprovacao.PROPOSTO
APROVADO = SituacaoDeAprovacao.APROVADO
OPUS = "claude-opus-5-5"


def _cenario(situacao: SituacaoDeAprovacao = PROPOSTO) -> tuple[Cenario, ConceitoId]:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica(conferencia=True)
    return cenario, cenario.conceito(situacao, nome="Status HTTP")


def _propor(
    cenario: Cenario, conceito: ConceitoId, *pedidos: tuple[str, str], duvidoso: bool = False
) -> CardsPropostos:
    return cenario.propor_cards_sem_repetir().executar(
        conceito_id=conceito,
        cards=[
            CardProposto(frente=f, verso=v, duvidoso=duvidoso, modelo="GPT Sol") for f, v in pedidos
        ],
        origem=OrigemDoCard.DESPEJO,
    )


def _um(cenario: Cenario, conceito: ConceitoId, verso: str = "200") -> CardId:
    [card_id] = _propor(cenario, conceito, ("Status de não encontrado?", verso)).card_ids
    return card_id


def _card(cenario: Cenario, card_id: CardId) -> Card:
    card = cenario.cards.obter(card_id)
    assert card is not None
    return card


def _parecer(
    cenario: Cenario,
    card_id: CardId,
    veredito: Veredito,
    motivo: str = "motivo",
    *,
    frente: str | None = None,
    verso: str | None = None,
) -> ResultadoDoParecer:
    return cenario.dar_parecer().executar(
        card_id=card_id,
        veredito=veredito,
        motivo=motivo,
        modelo=OPUS,
        frente=frente,
        verso=verso,
    )


def test_com_a_conferencia_ligada_o_card_espera_em_vez_de_entrar() -> None:
    cenario, conceito = _cenario()

    resultado = _propor(cenario, conceito, ("Status de não encontrado?", "404"))

    [card_id] = resultado.card_ids
    assert (resultado.aprovados, resultado.aguardando) == ((), (card_id,))
    assert _card(cenario, card_id).aguarda_conferencia
    assert _card(cenario, card_id).modelo_declarado == "GPT Sol"
    assert cenario.conceitos.situacao_do(conceito) is PROPOSTO
    assert cenario.iniciar_sessao().executar().novos == ()


def test_sem_a_conferencia_o_card_entra_como_antes() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()
    conceito = cenario.conceito(APROVADO)

    resultado = _propor(cenario, conceito, ("Status de não encontrado?", "404"))

    assert (resultado.aprovados, resultado.aguardando) == (resultado.card_ids, ())


def test_o_que_a_politica_segura_nao_vai_para_a_conferencia() -> None:
    cenario, conceito = _cenario()

    resultado = _propor(cenario, conceito, ("Status de não encontrado?", "404"), duvidoso=True)

    assert resultado.aguardando == ()
    assert len(resultado.retidos) == 1
    assert cenario.listar_para_conferir().executar() == ()


def test_o_conferente_recebe_o_card_com_o_contexto() -> None:
    cenario, conceito = _cenario(APROVADO)
    cenario.card_ativo(conceito, "O que quer dizer 201?")
    card_id = _um(cenario, conceito, "404")
    cenario.fontes.textos_por_card[card_id] = "vi na aula que 404 é não encontrado"

    [para_conferir] = cenario.listar_para_conferir().executar()

    assert (para_conferir.card_id, para_conferir.conceito) == (card_id, "Status HTTP")
    assert para_conferir.outras_frentes == ("O que quer dizer 201?",)
    assert para_conferir.texto_de_origem == "vi na aula que 404 é não encontrado"


def test_aprovar_poe_o_card_e_o_conceito_para_valer() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito, "404")

    resultado = _parecer(cenario, card_id, Veredito.APROVAR, motivo="")

    assert resultado is ResultadoDoParecer.APROVADO
    aprovacao = _card(cenario, card_id).aprovacao
    assert aprovacao is not None
    assert aprovacao.por is Aprovador.CONFERENCIA
    assert cenario.conceitos.situacao_do(conceito) is APROVADO
    assert [c.card_id for c in cenario.iniciar_sessao().executar().novos] == [card_id]
    assert cenario.listar_para_conferir().executar() == ()


def test_corrigir_muda_o_texto_guarda_o_anterior_e_mostra_o_que_foi_feito() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito, "200")

    resultado = _parecer(cenario, card_id, Veredito.CORRIGIR, "200 é OK.", verso="404")

    assert resultado is ResultadoDoParecer.CORRIGIDO
    assert _card(cenario, card_id).conteudo.verso == "404"
    assert [v.conteudo.verso for v in cenario.cards.versoes_do_conceito(conceito)] == ["200"]
    [entrou] = cenario.consultar_automacao().executar().entraram
    assert entrou.conferencia is not None
    assert (entrou.conferencia.veredito, entrou.conferencia.motivo) == (
        Veredito.CORRIGIR,
        "200 é OK.",
    )
    assert (entrou.conferencia.modelo, entrou.conferencia.antes_verso) == (OPUS, "200")


def test_correcao_que_repete_outro_card_fica_retida_e_o_original_fica() -> None:
    cenario, conceito = _cenario(APROVADO)
    cenario.card_ativo(conceito, "Status de não encontrado no HTTP?")
    [card_id] = _propor(cenario, conceito, ("Qual código vem quando some?", "404")).card_ids

    resultado = _parecer(
        cenario,
        card_id,
        Veredito.CORRIGIR,
        frente="Status de não encontrado no HTTP?",
    )

    assert resultado is ResultadoDoParecer.RETIDO
    card = _card(cenario, card_id)
    assert card.conteudo.frente == "Qual código vem quando some?"
    assert card.retido_por is not None
    assert "parecida" in card.retido_por


def test_correcao_que_nao_muda_nada_vale_como_aprovacao() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito, "404")

    assert _parecer(cenario, card_id, Veredito.CORRIGIR, verso="404") is ResultadoDoParecer.APROVADO
    assert cenario.cards.versoes_do_conceito(conceito) == []


def test_corrigir_sem_texto_novo_e_recusado() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito)

    with pytest.raises(ParecerInvalido):
        _parecer(cenario, card_id, Veredito.CORRIGIR)


def test_reter_deixa_na_fila_com_o_motivo() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito)

    resultado = _parecer(cenario, card_id, Veredito.RETER, "Não tenho certeza.")

    assert resultado is ResultadoDoParecer.RETIDO
    [proposta] = cenario.listar_propostas().executar()
    assert [(c.retido_por, c.aguarda_conferencia) for c in proposta.cards] == [
        ("Na conferência: Não tenho certeza.", False)
    ]
    assert cenario.conceitos.situacao_do(conceito) is PROPOSTO


def test_o_rafael_decidiu_antes_e_o_parecer_nao_muda_nada() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito)
    cenario.descartar_card().executar(card_id=card_id)

    assert _parecer(cenario, card_id, Veredito.APROVAR) is ResultadoDoParecer.IGNORADO
    assert _card(cenario, card_id).situacao is SituacaoDoCard.DESCARTADO


def test_com_a_aprovacao_automatica_desligada_nada_entra_pela_conferencia() -> None:
    cenario, conceito = _cenario()
    card_id = _um(cenario, conceito)
    cenario.ligar_aprovacao_automatica(ligada=False)

    assert cenario.listar_para_conferir().executar() == ()
    assert _parecer(cenario, card_id, Veredito.APROVAR) is ResultadoDoParecer.IGNORADO
    assert _card(cenario, card_id).situacao is SituacaoDoCard.PROPOSTO


def test_o_painel_conta_quem_espera_a_conferencia() -> None:
    cenario, conceito = _cenario()
    _um(cenario, conceito)

    painel = cenario.consultar_automacao().executar()

    assert (painel.conferencia, painel.esperando_conferencia) == (True, 1)
    assert painel.entraram == ()
