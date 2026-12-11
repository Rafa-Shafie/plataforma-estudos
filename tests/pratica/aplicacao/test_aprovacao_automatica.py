"""A aprovação automática que o Rafael liga (ADR 0042), com fakes."""

from __future__ import annotations

from datetime import timedelta

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.aprovacao_automatica import (
    AprovarTudoDaFila,
    ConsultarAutomacao,
    DesfazerLote,
    PainelDaAutomacao,
)
from estudos.pratica.contratos.card import (
    CardId,
    CardProposto,
    CardsPropostos,
    OrigemDoCard,
    VersaoId,
)
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Aprovador, Card, SituacaoDoCard
from estudos.pratica.dominio.politica_de_aprovacao import VERSAO_DA_POLITICA
from tests.pratica.aplicacao.cenario import Cenario

PROPOSTO = SituacaoDeAprovacao.PROPOSTO
APROVADO = SituacaoDeAprovacao.APROVADO


def _propor(cenario: Cenario, conceito: ConceitoId, *pedidos: CardProposto) -> CardsPropostos:
    return cenario.propor_cards_sem_repetir().executar(
        conceito_id=conceito, cards=pedidos, origem=OrigemDoCard.ASSISTENTE
    )


def _pedido(frente: str, verso: str = "resposta", *, duvidoso: bool = False) -> CardProposto:
    return CardProposto(frente=frente, verso=verso, duvidoso=duvidoso)


def _card(cenario: Cenario, card_id: CardId) -> Card:
    card = cenario.cards.obter(card_id)
    assert card is not None
    return card


def _painel(cenario: Cenario) -> PainelDaAutomacao:
    return ConsultarAutomacao(
        cards=cenario.cards,
        conceitos=cenario.conceitos,
        politica=cenario.politica,
        relogio=cenario.relogio,
    ).executar()


def _aprovar_tudo(cenario: Cenario, conceitos: list[ConceitoId], cards: list[CardId]) -> int:
    return len(
        AprovarTudoDaFila(
            cards=cenario.cards,
            conceitos=cenario.conceitos,
            comandos=cenario.conceitos,
            relogio=cenario.relogio,
        ).executar(conceito_ids=conceitos, card_ids=cards)
    )


def test_desligada_tudo_fica_como_antes() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(PROPOSTO, nome="Heap")

    resultado = _propor(cenario, conceito, _pedido("O que é um heap?"))

    [card_id] = resultado.card_ids
    assert (resultado.aprovados, resultado.retidos) == ((), ())
    assert _card(cenario, card_id).situacao is SituacaoDoCard.PROPOSTO
    assert _card(cenario, card_id).retido_por is None
    assert cenario.conceitos.situacao_do(conceito) is PROPOSTO


def test_ligada_o_card_valido_entra_e_leva_o_conceito_novo() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()
    conceito = cenario.conceito(PROPOSTO, nome="Heap")

    resultado = _propor(cenario, conceito, _pedido("O que é um heap?"))

    [card_id] = resultado.card_ids
    assert resultado.aprovados == (card_id,)
    assert cenario.conceitos.situacao_do(conceito) is APROVADO
    aprovacao = _card(cenario, card_id).aprovacao
    assert aprovacao is not None
    assert (aprovacao.por, aprovacao.versao_da_politica) == (
        Aprovador.POLITICA,
        VERSAO_DA_POLITICA,
    )
    assert aprovacao.em == cenario.relogio.agora()
    assert [c.card_id for c in cenario.iniciar_sessao().executar().novos] == [card_id]


def test_o_repetido_nao_cria_card_e_o_parecido_espera_com_o_motivo() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(nome="Heap")
    cenario.card_ativo(conceito, "Custo de inserir no heap?")
    cenario.ligar_aprovacao_automatica()

    resultado = _propor(
        cenario,
        conceito,
        _pedido("custo de inserir no  HEAP?"),
        _pedido("Qual o custo de inserir em um heap?"),
    )

    assert resultado.frentes_repetidas == ("custo de inserir no  HEAP?",)
    [retido] = resultado.retidos
    assert resultado.aprovados == ()
    assert "Custo de inserir no heap?" in retido.motivo
    assert _card(cenario, retido.card_id).situacao is SituacaoDoCard.PROPOSTO
    assert _card(cenario, retido.card_id).retido_por == retido.motivo


def test_de_duas_parecidas_no_mesmo_pedido_so_a_primeira_entra() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()

    resultado = _propor(
        cenario,
        cenario.conceito(nome="Heap"),
        _pedido("O que é um heap?"),
        _pedido("O que é uma heap"),
    )

    assert resultado.aprovados == (resultado.card_ids[0],)
    assert [r.card_id for r in resultado.retidos] == [resultado.card_ids[1]]


def test_o_duvidoso_e_o_verso_igual_a_frente_esperam() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()
    conceito = cenario.conceito(PROPOSTO, nome="Heap")

    resultado = _propor(
        cenario,
        conceito,
        _pedido("Custo de achar o menor?", duvidoso=True),
        _pedido("Heapify", "heapify"),
    )

    duvidoso, igual = resultado.retidos
    assert "duvidoso" in duvidoso.motivo
    assert "igual à frente" in igual.motivo
    # Nada entrou: o conceito novo continua esperando junto com os cards.
    assert resultado.aprovados == ()
    assert cenario.conceitos.situacao_do(conceito) is PROPOSTO


def test_conceito_novo_com_nome_parecido_nao_entra_sozinho() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()
    cenario.conceito(nome="Árvore binária de busca")
    novo = cenario.conceito(PROPOSTO, nome="Busca em árvores binárias")

    resultado = _propor(cenario, novo, _pedido("Qual a propriedade de ordem?"))

    [retido] = resultado.retidos
    assert "Árvore binária de busca" in retido.motivo
    assert cenario.conceitos.situacao_do(novo) is PROPOSTO


def test_o_erro_corrigido_nao_volta_sozinho_com_outras_palavras() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(nome="Heap")
    card_id = cenario.card_ativo(conceito, "O heap é uma árvore ordenada?")
    cenario.cards.guardar_versao(
        _card(cenario, card_id).corrigir(
            conteudo=_card(cenario, card_id).conteudo,
            tratar_como_novo=False,
            versao_id=VersaoId(cenario.ids.novo()),
            instante=cenario.relogio.agora(),
        )
    )
    cenario.ligar_aprovacao_automatica()

    resultado = _propor(cenario, conceito, _pedido("É o heap uma árvore ordenada?"))

    assert resultado.aprovados == ()


def test_o_painel_mostra_o_que_entrou_sozinho_nos_ultimos_dias() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()
    conceito = cenario.conceito(nome="Heap")
    [antigo] = _propor(cenario, conceito, _pedido("O que é um heap?")).card_ids
    cenario.relogio.avancar(timedelta(days=8))
    [novo] = _propor(cenario, conceito, _pedido("Custo de inserir?")).card_ids

    painel = _painel(cenario)

    assert antigo != novo
    assert painel.ligada
    [entrada] = painel.entraram
    assert (entrada.card_id, entrada.conceito, entrada.frente) == (
        novo,
        "Heap",
        "Custo de inserir?",
    )
    assert painel.lote is None


def test_desligar_para_a_automacao_e_nao_mexe_no_que_ja_entrou() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica()
    conceito = cenario.conceito(nome="Heap")
    [entrou] = _propor(cenario, conceito, _pedido("O que é um heap?")).card_ids

    cenario.ligar_aprovacao_automatica(ligada=False)
    [esperou] = _propor(cenario, conceito, _pedido("Custo de inserir?")).card_ids

    assert _card(cenario, entrou).situacao is SituacaoDoCard.ATIVO
    assert _card(cenario, esperou).situacao is SituacaoDoCard.PROPOSTO


def test_aprovar_tudo_e_do_rafael_e_so_o_que_estava_na_tela() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(PROPOSTO, nome="Heap")
    na_tela = cenario.cards_propostos(conceito, "um?", "dois?")
    [chegou_depois] = cenario.cards_propostos(conceito, "três?")
    cenario.descartar_card().executar(card_id=na_tela[1])

    aprovados = _aprovar_tudo(cenario, [conceito], na_tela)

    assert aprovados == 1
    assert cenario.conceitos.situacao_do(conceito) is APROVADO
    aprovacao = _card(cenario, na_tela[0]).aprovacao
    assert aprovacao is not None
    assert aprovacao.por is Aprovador.LOTE
    assert _card(cenario, na_tela[1]).situacao is SituacaoDoCard.DESCARTADO
    assert _card(cenario, chegou_depois).situacao is SituacaoDoCard.PROPOSTO


def test_desfazer_o_lote_devolve_so_o_que_nao_foi_visto_e_guarda_o_historico() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(PROPOSTO, nome="Heap")
    visto, nao_visto = cenario.cards_propostos(conceito, "um?", "dois?")
    _aprovar_tudo(cenario, [conceito], [visto, nao_visto])
    cenario.responder_card().executar(card_id=visto, nota=Nota.BOM)
    lote = _painel(cenario).lote
    assert lote is not None
    assert lote.nao_vistos == 1

    devolvidos = DesfazerLote(cards=cenario.cards).executar()

    assert devolvidos == [nao_visto]
    assert _card(cenario, nao_visto).situacao is SituacaoDoCard.PROPOSTO
    assert _card(cenario, visto).situacao is SituacaoDoCard.ATIVO
    assert cenario.revisoes.primeiro_dia_de_estudo() is not None
    assert _painel(cenario).lote is None


def test_aprovar_um_a_um_tambem_deixa_rastro() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    aprovacao = _card(cenario, card_id).aprovacao

    assert aprovacao is not None
    assert (aprovacao.por, aprovacao.versao_da_politica) == (Aprovador.RAFAEL, None)
