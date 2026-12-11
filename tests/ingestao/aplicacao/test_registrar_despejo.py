"""RegistrarDespejo: guarda o texto e cria as propostas que saíram dele (ADR 0029)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.ingestao.aplicacao.erros import DespejoGrandeDemais
from estudos.ingestao.aplicacao.registrar_despejo import (
    MAXIMO_DE_CARDS_POR_DESPEJO,
    MAXIMO_DE_CONCEITOS_NOVOS,
    CardsParaConceito,
    ConceitoNovoDoDespejo,
    RegistrarDespejo,
)
from estudos.ingestao.dominio.despejo import TAMANHO_MAXIMO_DO_TEXTO
from estudos.ingestao.dominio.erros import DespejoInvalido
from estudos.pratica.contratos.card import CardProposto, OrigemDoCard
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.ingestao.aplicacao.fakes import (
    ComandosDeCardsAnotados,
    ComandosDeConceitosAnotados,
    RepositorioDeDespejosEmMemoria,
)

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
NOITE = datetime(2026, 12, 7, 22, 0, tzinfo=SAO_PAULO)
JA_EXISTE = ConceitoId(UUID(int=500))


class _Calendario:
    """O dia vira às 03:00, como na revisão."""

    fuso = SAO_PAULO

    def dia_de_estudo(self, instante: datetime) -> date:
        return (instante.astimezone(SAO_PAULO) - timedelta(hours=time(3).hour)).date()


class _Cenario:
    def __init__(self) -> None:
        ids = GeradorDeIdsSequencial()
        self.relogio = RelogioFixo(NOITE)
        self.despejos = RepositorioDeDespejosEmMemoria()
        self.conceitos = ComandosDeConceitosAnotados(ids)
        self.cards = ComandosDeCardsAnotados(ids)
        self.caso = RegistrarDespejo(
            despejos=self.despejos,
            calendario=_Calendario(),
            conceitos=self.conceitos,
            cards=self.cards,
            ids=ids,
            relogio=self.relogio,
        )


def _card(frente: str = "O que é?") -> CardProposto:
    return CardProposto(frente=frente, verso="resposta")


def test_guarda_o_texto_e_cria_as_propostas_com_origem_despejo() -> None:
    cenario = _Cenario()

    registrado = cenario.caso.executar(
        texto="  AVL gira para balancear.  ",
        conceitos_novos=[
            ConceitoNovoDoDespejo(
                nome="Rotação em AVL",
                area="Árvores",
                nivel=NivelDoConceito.INTERMEDIARIO,
                cards=(_card(), _card("Quando gira?")),
            )
        ],
        cards_para_conceitos=[CardsParaConceito(conceito_id=JA_EXISTE, cards=(_card("Custo?"),))],
    )

    assert cenario.conceitos.propostos == [
        ("Rotação em AVL", "Árvores", NivelDoConceito.INTERMEDIARIO)
    ]
    assert [origem for _, _, origem in cenario.cards.pedidos] == [OrigemDoCard.DESPEJO] * 2
    assert cenario.cards.pedidos[1][0] == JA_EXISTE
    [despejo] = cenario.despejos.despejos
    assert despejo.texto == "AVL gira para balancear."
    assert despejo.dia_de_estudo == date(2026, 12, 7)
    assert despejo.registrado_em == NOITE
    assert registrado.despejo_id == despejo.id
    assert not registrado.ja_registrado
    assert registrado.conceito_ids == despejo.conceito_ids
    assert len(registrado.conceito_ids) == 1
    assert registrado.card_ids == despejo.card_ids
    assert len(registrado.card_ids) == 3


def test_a_resposta_avisa_o_que_era_repetido() -> None:
    cenario = _Cenario()

    registrado = cenario.caso.executar(
        texto="texto",
        cards_para_conceitos=[
            CardsParaConceito(conceito_id=JA_EXISTE, cards=(_card("repetida"), _card()))
        ],
    )

    assert registrado.frentes_repetidas == ("repetida",)
    assert len(registrado.card_ids) == 1


def test_o_mesmo_texto_no_mesmo_dia_de_estudo_nao_registra_de_novo() -> None:
    cenario = _Cenario()
    primeiro = cenario.caso.executar(
        texto="AVL gira.",
        conceitos_novos=[ConceitoNovoDoDespejo(nome="AVL", cards=(_card(),))],
    )
    # Depois da meia-noite ainda é o mesmo dia de estudo: ele só vira às 03:00.
    cenario.relogio.avancar(timedelta(hours=4))

    de_novo = cenario.caso.executar(
        texto="  AVL   gira.\n",
        conceitos_novos=[ConceitoNovoDoDespejo(nome="Outro", cards=())],
    )

    assert de_novo.ja_registrado
    assert (de_novo.despejo_id, de_novo.conceito_ids, de_novo.card_ids) == (
        primeiro.despejo_id,
        primeiro.conceito_ids,
        primeiro.card_ids,
    )
    assert len(cenario.conceitos.propostos) == 1
    assert len(cenario.despejos.despejos) == 1


def test_no_dia_de_estudo_seguinte_registra_de_novo() -> None:
    cenario = _Cenario()
    cenario.caso.executar(texto="AVL gira.")
    cenario.relogio.avancar(timedelta(days=1))

    outro = cenario.caso.executar(texto="AVL gira.")

    assert not outro.ja_registrado
    assert len(cenario.despejos.despejos) == 2


@pytest.mark.parametrize("texto", ["", "   \n "])
def test_texto_vazio_e_recusado_sem_criar_nada(texto: str) -> None:
    cenario = _Cenario()

    with pytest.raises(DespejoInvalido):
        cenario.caso.executar(
            texto=texto, conceitos_novos=[ConceitoNovoDoDespejo(nome="AVL", cards=())]
        )

    assert cenario.conceitos.propostos == []


def test_texto_longo_demais_e_recusado() -> None:
    with pytest.raises(DespejoInvalido):
        _Cenario().caso.executar(texto="x" * (TAMANHO_MAXIMO_DO_TEXTO + 1))


def test_conceitos_novos_demais_sao_recusados_sem_criar_nada() -> None:
    cenario = _Cenario()
    demais = [
        ConceitoNovoDoDespejo(nome=f"c{n}", cards=()) for n in range(MAXIMO_DE_CONCEITOS_NOVOS + 1)
    ]

    with pytest.raises(DespejoGrandeDemais):
        cenario.caso.executar(texto="t", conceitos_novos=demais)

    assert cenario.conceitos.propostos == []


def test_cards_demais_somando_tudo_sao_recusados_sem_criar_nada() -> None:
    cenario = _Cenario()
    metade = tuple(_card(f"p{n}") for n in range(MAXIMO_DE_CARDS_POR_DESPEJO // 2 + 1))

    with pytest.raises(DespejoGrandeDemais):
        cenario.caso.executar(
            texto="t",
            conceitos_novos=[ConceitoNovoDoDespejo(nome="AVL", cards=metade)],
            cards_para_conceitos=[CardsParaConceito(conceito_id=JA_EXISTE, cards=metade)],
        )

    assert cenario.conceitos.propostos == []
    assert cenario.cards.pedidos == []


def test_conceito_que_ja_existe_recebe_os_cards_e_a_resposta_avisa() -> None:
    cenario = _Cenario()
    cenario.conceitos.existentes["Heap"] = JA_EXISTE

    registrado = cenario.caso.executar(
        texto="texto",
        conceitos_novos=[
            ConceitoNovoDoDespejo(nome="Heap", cards=(_card(),)),
            ConceitoNovoDoDespejo(nome="Pilha", cards=(_card(),)),
        ],
    )

    assert [(c.conceito_id, c.nome) for c in registrado.conceitos_reaproveitados] == [
        (JA_EXISTE, "Heap")
    ]
    assert cenario.cards.pedidos[0][0] == JA_EXISTE
    assert len(registrado.card_ids) == 2
    # Só o que o despejo criou entra na ligação dele.
    [despejo] = cenario.despejos.despejos
    assert despejo.conceito_ids == registrado.conceito_ids
    assert len(despejo.conceito_ids) == 1
    assert JA_EXISTE not in despejo.conceito_ids


def test_o_mesmo_conceito_duas_vezes_no_despejo_vira_um_so_sem_aviso() -> None:
    cenario = _Cenario()

    registrado = cenario.caso.executar(
        texto="texto",
        conceitos_novos=[
            ConceitoNovoDoDespejo(nome="Heap", cards=(_card("a"),)),
            ConceitoNovoDoDespejo(nome="Heap", cards=(_card("b"),)),
        ],
    )

    assert len(registrado.conceito_ids) == 1
    assert registrado.conceitos_reaproveitados == ()
    assert [pedido[0] for pedido in cenario.cards.pedidos] == [registrado.conceito_ids[0]] * 2
