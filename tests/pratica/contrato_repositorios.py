"""Contrato dos repositórios de Prática: o fake e o Postgres precisam se comportar igual.

As classes abaixo não são coletadas pelo pytest (o nome não começa com Test). Cada
implementação herda a classe e fornece a fixture (`cards` ou `revisoes`).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeCards, RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card, OrigemDoCard, SituacaoDoCard
from estudos.pratica.dominio.conteudo import PerguntaResposta
from estudos.pratica.dominio.revisao import Revisao

BASE = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
AGORA = BASE + timedelta(days=10)
FIM_DO_DIA = AGORA + timedelta(hours=6)


CONCEITO = ConceitoId(UUID(int=1000))


def um_card(
    numero: int,
    *,
    situacao: SituacaoDoCard = SituacaoDoCard.ATIVO,
    agenda: EstadoDeAgenda | None = None,
    frente: str | None = None,
    criado_em: datetime | None = None,
    conceito_id: ConceitoId = CONCEITO,
) -> Card:
    """Card de id `numero`, criado `numero` minutos depois de BASE (se não disser o contrário)."""
    return Card(
        id=CardId(UUID(int=numero)),
        conceito_id=conceito_id,
        conteudo=PerguntaResposta(frente=frente or f"p{numero}", verso=f"r{numero}"),
        origem=OrigemDoCard.DESPEJO,
        situacao=situacao,
        agenda=agenda,
        criado_em=criado_em or BASE + timedelta(minutes=numero),
    )


def uma_agenda(vence_em: datetime, *, por_dia: bool) -> EstadoDeAgenda:
    return EstadoDeAgenda(vence_em=vence_em, por_dia=por_dia, dados_do_algoritmo="dados-opacos")


def _ids(cards: Sequence[Card]) -> list[int]:
    return [card.id.int for card in cards]


class ContratoDoRepositorioDeCards:
    def test_guarda_e_devolve_o_card_com_tudo(self, cards: RepositorioDeCards) -> None:
        card = um_card(
            1,
            agenda=uma_agenda(AGORA, por_dia=True),
            frente='O que é uma árvore B+? "aspas" e acentuação: ção',
        )

        cards.salvar(card)
        guardado = cards.obter(card.id)

        assert guardado is not None
        assert guardado.id == card.id
        assert guardado.conceito_id == card.conceito_id
        assert guardado.conteudo == card.conteudo
        assert guardado.origem is OrigemDoCard.DESPEJO
        assert guardado.situacao is SituacaoDoCard.ATIVO
        assert guardado.agenda == card.agenda
        assert guardado.criado_em == card.criado_em

    def test_card_sem_agenda_volta_sem_agenda(self, cards: RepositorioDeCards) -> None:
        cards.salvar(um_card(1))

        guardado = cards.obter(CardId(UUID(int=1)))

        assert guardado is not None
        assert guardado.agenda is None

    def test_card_inexistente_devolve_none(self, cards: RepositorioDeCards) -> None:
        assert cards.obter(CardId(UUID(int=404))) is None

    def test_salvar_de_novo_atualiza_o_card(self, cards: RepositorioDeCards) -> None:
        card = um_card(1, situacao=SituacaoDoCard.PROPOSTO)
        cards.salvar(card)

        card.aprovar()
        cards.salvar(card)

        guardado = cards.obter(card.id)
        assert guardado is not None
        assert guardado.situacao is SituacaoDoCard.ATIVO

    def test_novos_saem_por_ordem_de_criacao_e_so_os_ativos_sem_agenda(
        self, cards: RepositorioDeCards
    ) -> None:
        for numero in (3, 1, 2):  # salvos fora de ordem de propósito
            cards.salvar(um_card(numero))
        cards.salvar(um_card(4, situacao=SituacaoDoCard.PROPOSTO))
        cards.salvar(um_card(5, situacao=SituacaoDoCard.DESCARTADO))
        cards.salvar(um_card(6, agenda=uma_agenda(AGORA, por_dia=True)))

        assert _ids(cards.listar_novos(limite=10)) == [1, 2, 3]

    def test_novos_respeitam_o_limite(self, cards: RepositorioDeCards) -> None:
        for numero in (1, 2, 3):
            cards.salvar(um_card(numero))

        assert _ids(cards.listar_novos(limite=2)) == [1, 2]
        assert cards.listar_novos(limite=0) == []

    def test_vencidos_por_dia_valem_ate_o_fim_do_dia_de_estudo(
        self, cards: RepositorioDeCards
    ) -> None:
        cards.salvar(um_card(1, agenda=uma_agenda(AGORA + timedelta(hours=3), por_dia=True)))
        cards.salvar(um_card(2, agenda=uma_agenda(AGORA - timedelta(days=5), por_dia=True)))
        cards.salvar(um_card(3, agenda=uma_agenda(FIM_DO_DIA, por_dia=True)))  # já é o dia seguinte

        vencidos = cards.listar_vencidos(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert _ids(vencidos) == [2, 1]  # do vencimento mais antigo ao mais novo

    def test_vencidos_por_hora_valem_so_na_hora_exata(self, cards: RepositorioDeCards) -> None:
        cards.salvar(um_card(1, agenda=uma_agenda(AGORA, por_dia=False)))
        cards.salvar(um_card(2, agenda=uma_agenda(AGORA - timedelta(minutes=1), por_dia=False)))
        cards.salvar(um_card(3, agenda=uma_agenda(AGORA + timedelta(seconds=1), por_dia=False)))

        vencidos = cards.listar_vencidos(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert _ids(vencidos) == [2, 1]

    def test_so_card_ativo_e_ja_respondido_pode_estar_vencido(
        self, cards: RepositorioDeCards
    ) -> None:
        antiga = uma_agenda(AGORA - timedelta(days=30), por_dia=True)
        cards.salvar(um_card(1, situacao=SituacaoDoCard.PROPOSTO, agenda=antiga))
        cards.salvar(um_card(2, situacao=SituacaoDoCard.DESCARTADO, agenda=antiga))
        cards.salvar(um_card(3))  # ativo, mas novo
        cards.salvar(um_card(4, agenda=antiga))

        vencidos = cards.listar_vencidos(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert _ids(vencidos) == [4]

    def test_vencimentos_iguais_desempatam_pelo_id(self, cards: RepositorioDeCards) -> None:
        mesma_hora = uma_agenda(AGORA - timedelta(days=1), por_dia=True)
        cards.salvar(um_card(8, agenda=mesma_hora))
        cards.salvar(um_card(7, agenda=mesma_hora))

        vencidos = cards.listar_vencidos(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert _ids(vencidos) == [7, 8]

    def test_aguardando_sao_os_por_hora_que_vencem_depois_de_agora_e_ainda_hoje(
        self, cards: RepositorioDeCards
    ) -> None:
        daqui_a_10_min = AGORA + timedelta(minutes=10)
        daqui_a_1_min = AGORA + timedelta(minutes=1)
        cards.salvar(um_card(1, agenda=uma_agenda(daqui_a_10_min, por_dia=False)))
        cards.salvar(um_card(2, agenda=uma_agenda(daqui_a_1_min, por_dia=False)))
        cards.salvar(um_card(3, agenda=uma_agenda(AGORA, por_dia=False)))  # já venceu
        cards.salvar(um_card(4, agenda=uma_agenda(FIM_DO_DIA, por_dia=False)))  # é amanhã
        cards.salvar(um_card(5, agenda=uma_agenda(daqui_a_10_min, por_dia=True)))  # por dia
        cards.salvar(
            um_card(
                6,
                situacao=SituacaoDoCard.DESCARTADO,
                agenda=uma_agenda(daqui_a_10_min, por_dia=False),
            )
        )
        cards.salvar(um_card(7))  # novo

        aguardando = cards.vencimentos_aguardando(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert list(aguardando) == [daqui_a_1_min, daqui_a_10_min]

    def test_sem_cards_aguardando_devolve_vazio(self, cards: RepositorioDeCards) -> None:
        cards.salvar(um_card(1))

        aguardando = cards.vencimentos_aguardando(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert list(aguardando) == []

    def test_listar_por_situacao_traz_so_a_pedida_do_mais_antigo_ao_mais_novo(
        self, cards: RepositorioDeCards
    ) -> None:
        for numero in (3, 1, 2):  # salvos fora de ordem de propósito
            cards.salvar(um_card(numero, situacao=SituacaoDoCard.PROPOSTO))
        cards.salvar(um_card(4))  # ativo
        cards.salvar(um_card(5, agenda=uma_agenda(AGORA, por_dia=True)))  # ativo já respondido
        cards.salvar(um_card(6, situacao=SituacaoDoCard.DESCARTADO))

        propostos = cards.listar_por_situacao(situacao=SituacaoDoCard.PROPOSTO)
        ativos = cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
        descartados = cards.listar_por_situacao(situacao=SituacaoDoCard.DESCARTADO)

        assert _ids(propostos) == [1, 2, 3]
        assert _ids(ativos) == [4, 5]
        assert _ids(descartados) == [6]

    def test_listar_por_situacao_desempata_pelo_id(self, cards: RepositorioDeCards) -> None:
        for numero in (8, 7):
            cards.salvar(um_card(numero, situacao=SituacaoDoCard.PROPOSTO, criado_em=BASE))

        propostos = cards.listar_por_situacao(situacao=SituacaoDoCard.PROPOSTO)

        assert _ids(propostos) == [7, 8]

    def test_listar_por_situacao_devolve_o_card_com_tudo(self, cards: RepositorioDeCards) -> None:
        cards.salvar(um_card(1, situacao=SituacaoDoCard.PROPOSTO, frente="O que é um heap?"))

        [card] = cards.listar_por_situacao(situacao=SituacaoDoCard.PROPOSTO)

        assert card.conteudo == PerguntaResposta(frente="O que é um heap?", verso="r1")
        assert card.origem is OrigemDoCard.DESPEJO
        assert card.criado_em == BASE + timedelta(minutes=1)

    def test_listar_do_conceito_traz_so_os_dele_na_situacao_pedida(
        self, cards: RepositorioDeCards
    ) -> None:
        outro = ConceitoId(UUID(int=2000))
        for numero in (3, 1):  # salvos fora de ordem de propósito
            cards.salvar(um_card(numero, situacao=SituacaoDoCard.PROPOSTO))
        cards.salvar(um_card(2, situacao=SituacaoDoCard.PROPOSTO, conceito_id=outro))
        cards.salvar(um_card(4))  # ativo, do conceito
        cards.salvar(um_card(5, situacao=SituacaoDoCard.DESCARTADO))

        propostos = cards.listar_do_conceito(conceito_id=CONCEITO, situacao=SituacaoDoCard.PROPOSTO)
        ativos = cards.listar_do_conceito(conceito_id=CONCEITO, situacao=SituacaoDoCard.ATIVO)
        do_outro = cards.listar_do_conceito(conceito_id=outro, situacao=SituacaoDoCard.PROPOSTO)

        assert _ids(propostos) == [1, 3]
        assert _ids(ativos) == [4]
        assert _ids(do_outro) == [2]

    def test_listar_do_conceito_desempata_pelo_id(self, cards: RepositorioDeCards) -> None:
        for numero in (8, 7):
            cards.salvar(um_card(numero, situacao=SituacaoDoCard.PROPOSTO, criado_em=BASE))

        propostos = cards.listar_do_conceito(conceito_id=CONCEITO, situacao=SituacaoDoCard.PROPOSTO)

        assert _ids(propostos) == [7, 8]

    def test_salvar_de_novo_guarda_a_edicao(self, cards: RepositorioDeCards) -> None:
        card = um_card(1, situacao=SituacaoDoCard.PROPOSTO)
        cards.salvar(card)

        card.editar(conteudo=PerguntaResposta(frente="nova frente", verso="novo verso"))
        cards.salvar(card)

        guardado = cards.obter(card.id)
        assert guardado is not None
        assert guardado.conteudo == PerguntaResposta(frente="nova frente", verso="novo verso")


def uma_revisao(numero: int, dia: date, *, era_nova: bool) -> Revisao:
    return Revisao(
        id=RevisaoId(UUID(int=numero)),
        card_id=CardId(UUID(int=numero)),
        conceito_id=ConceitoId(UUID(int=1000)),
        nota=Nota.BOM,
        revisada_em=BASE,
        dia_de_estudo=dia,
        era_nova=era_nova,
    )


class ContratoDoRepositorioDeRevisoes:
    def test_conta_so_as_primeiras_respostas_do_dia(self, revisoes: RepositorioDeRevisoes) -> None:
        dia = date(2026, 12, 2)
        revisoes.registrar(uma_revisao(1, dia, era_nova=True))
        revisoes.registrar(uma_revisao(2, dia, era_nova=True))
        revisoes.registrar(uma_revisao(3, dia, era_nova=False))  # rever não consome o limite
        revisoes.registrar(uma_revisao(4, date(2026, 12, 3), era_nova=True))

        assert revisoes.contar_novas_no_dia(dia) == 2
        assert revisoes.contar_novas_no_dia(date(2026, 12, 3)) == 1
        assert revisoes.contar_novas_no_dia(date(2026, 12, 4)) == 0
