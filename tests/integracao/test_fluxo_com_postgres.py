"""Os casos de uso de Conhecimento e Prática funcionando juntos sobre o Postgres real."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import time, timedelta
from typing import Final

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from estudos.compartilhado.evento import EventoDeDominio, PublicadorDeEventos
from estudos.conhecimento.adaptadores.saida.repositorio_de_conceitos import (
    RepositorioDeConceitosPostgres,
)
from estudos.conhecimento.adaptadores.saida.repositorio_de_espacos import (
    RepositorioDeEspacosPostgres,
)
from estudos.conhecimento.adaptadores.saida.repositorio_de_prerequisitos import (
    RepositorioDePrerequisitosPostgres,
)
from estudos.conhecimento.aplicacao.consulta_de_conceitos import ConsultaDeConceitosPeloRepositorio
from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import AprovarConceito
from estudos.conhecimento.aplicacao.espacos import ConsultaDeEspacosPeloRepositorio
from estudos.conhecimento.aplicacao.prerequisitos import ConsultarPrerequisitos, LigarPrerequisito
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.curriculo.adaptadores.saida.repositorio_de_cursos import RepositorioDeCursosPostgres
from estudos.curriculo.aplicacao.consultas import ConsultaDeCursosPeloRepositorio
from estudos.plataforma.persistencia.outbox import PublicadorNoOutbox
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.adaptadores.saida.repositorio_de_metas import RepositorioDeMetasPostgres
from estudos.pratica.adaptadores.saida.repositorio_de_revisoes import (
    RepositorioDeRevisoesPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_de_tentativas import (
    RepositorioDeTentativasPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_do_foco import RepositorioDoFocoPostgres
from estudos.pratica.aplicacao.decidir_proposta_de_card import AprovarCard
from estudos.pratica.aplicacao.filas_dos_espacos import SepararPorEspaco
from estudos.pratica.aplicacao.iniciar_sessao import IniciarSessao, SessaoDeRevisao
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.aplicacao.responder_card import ResponderCard
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao

PEDIDOS: Final = [
    CardProposto(frente="O que é um heap?", verso="Árvore com a propriedade de heap."),
    CardProposto(frente="Custo de inserir num heap?", verso="O(log n)."),
    CardProposto(frente="Custo de achar o menor?", verso="O(1)."),
]


class Sistema:
    """Faz o papel da raiz de composição: liga os casos de uso a uma sessão do banco."""

    def __init__(
        self,
        sessao: Session,
        *,
        relogio: RelogioFixo,
        ids: GeradorDeIdsSequencial,
        publicador: PublicadorDeEventos | None = None,
        meta_de_novos: int = 2,
    ) -> None:
        self.conceitos = RepositorioDeConceitosPostgres(sessao)
        self.cards = RepositorioDeCardsPostgres(sessao)
        self.revisoes = RepositorioDeRevisoesPostgres(sessao)
        self.foco = RepositorioDoFocoPostgres(sessao)
        self.metas = RepositorioDeMetasPostgres(sessao)
        self.espacos = ConsultaDeEspacosPeloRepositorio(
            espacos=RepositorioDeEspacosPostgres(sessao)
        )
        self.tentativas = RepositorioDeTentativasPostgres(sessao)
        self.prerequisitos = ConsultarPrerequisitos(
            prerequisitos=RepositorioDePrerequisitosPostgres(sessao), conceitos=self.conceitos
        )
        self.cursos = ConsultaDeCursosPeloRepositorio(cursos=RepositorioDeCursosPostgres(sessao))
        self.consulta = ConsultaDeConceitosPeloRepositorio(conceitos=self.conceitos)
        self.publicador: PublicadorDeEventos = publicador or PublicadorNoOutbox(sessao)
        self.relogio = relogio
        self.ids = ids
        self.agendador = AgendadorFsrs(retencao_desejada=0.9)
        self.parametros = ParametrosDeRevisao(
            meta_de_novos_por_dia=meta_de_novos,
            fuso=SAO_PAULO,
            virada_do_dia=time(3, 0),
        )

    def preparar_cards_ativos(self) -> list[CardId]:
        conceito_id = ProporConceito(conceitos=self.conceitos, ids=self.ids).executar(
            nome="Heap", area="Árvores"
        )
        AprovarConceito(conceitos=self.conceitos).executar(conceito_id=conceito_id)
        card_ids = ProporCards(
            cards=self.cards, conceitos=self.consulta, ids=self.ids, relogio=self.relogio
        ).executar(conceito_id=conceito_id, cards=PEDIDOS, origem=OrigemDoCard.DESPEJO)
        for card_id in card_ids:
            AprovarCard(cards=self.cards, conceitos=self.consulta, relogio=self.relogio).executar(
                card_id=card_id
            )
        return card_ids

    def iniciar_sessao(self) -> SessaoDeRevisao:
        return IniciarSessao(
            filas=SepararPorEspaco(
                cards=self.cards,
                revisoes=self.revisoes,
                conceitos=self.consulta,
                espacos=self.espacos,
                metas=self.metas,
                foco=self.foco,
                cursos=self.cursos,
                relogio=self.relogio,
                parametros=self.parametros,
            ),
            cards=self.cards,
            conceitos=self.consulta,
            espacos=self.espacos,
            revisoes=self.revisoes,
            prerequisitos=self.prerequisitos,
            tentativas=self.tentativas,
            agendador=self.agendador,
            relogio=self.relogio,
            parametros=self.parametros,
        ).executar()

    def responder(self, card_id: CardId, nota: Nota, *, aquecimento: bool = False) -> None:
        ResponderCard(
            cards=self.cards,
            revisoes=self.revisoes,
            agendador=self.agendador,
            publicador=self.publicador,
            ids=self.ids,
            relogio=self.relogio,
            parametros=self.parametros,
        ).executar(card_id=card_id, nota=nota, aquecimento=aquecimento)


def test_um_dia_de_estudo_do_comeco_ao_fim(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()

    with fabrica.begin() as sessao:
        card_ids = Sistema(sessao, relogio=relogio, ids=ids).preparar_cards_ativos()

    # Sessão nova: tudo vem do banco. Limite de 2 novos por dia, 3 cards aprovados.
    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids)
        primeira = sistema.iniciar_sessao()
        assert [card.card_id for card in primeira.novos] == card_ids[:2]
        assert primeira.vencidos == ()
        sistema.responder(primeira.novos[0].card_id, Nota.BOM)

    # Respondeu 1 novo: sobra 1 do limite, e o card respondido volta em 10 minutos.
    with fabrica.begin() as sessao:
        depois = Sistema(sessao, relogio=relogio, ids=ids).iniciar_sessao()
        assert [card.card_id for card in depois.novos] == [card_ids[1]]
        assert depois.vencidos == ()

    relogio.avancar(timedelta(minutes=10))
    with fabrica.begin() as sessao:
        dez_minutos_depois = Sistema(sessao, relogio=relogio, ids=ids).iniciar_sessao()
        assert [card.card_id for card in dez_minutos_depois.vencidos] == [card_ids[0]]

    # O evento da resposta foi gravado no outbox, na mesma transação da revisão.
    with fabrica() as sessao:
        eventos = sessao.execute(text("select dados from plataforma.outbox")).all()
        assert [evento.dados["nota"] for evento in eventos] == ["bom"]
        assert eventos[0].dados["card_id"] == str(card_ids[0])


def test_o_limite_diario_renova_na_virada_das_03h(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    with fabrica.begin() as sessao:
        card_ids = Sistema(sessao, relogio=relogio, ids=ids).preparar_cards_ativos()
    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids)
        for card in sistema.iniciar_sessao().novos:
            sistema.responder(card.card_id, Nota.FACIL)  # os dois novos do dia

    with fabrica.begin() as sessao:
        assert Sistema(sessao, relogio=relogio, ids=ids).iniciar_sessao().novos == ()

    relogio.definir(MEIO_DIA.replace(day=3, hour=3, minute=0))  # virou o dia de estudo
    with fabrica.begin() as sessao:
        manha = Sistema(sessao, relogio=relogio, ids=ids).iniciar_sessao()
        assert [card.card_id for card in manha.novos] == [card_ids[2]]


class _PublicadorQueFalha:
    def publicar(self, eventos: Sequence[EventoDeDominio]) -> None:
        raise RuntimeError("o outbox caiu")


def _responder_com_o_outbox_fora_do_ar(
    fabrica: sessionmaker[Session],
    relogio: RelogioFixo,
    ids: GeradorDeIdsSequencial,
    card_id: CardId,
) -> None:
    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids, publicador=_PublicadorQueFalha())
        sistema.responder(card_id, Nota.BOM)


def test_se_algo_falha_no_meio_nada_fica_pela_metade(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    with fabrica.begin() as sessao:
        card_ids = Sistema(sessao, relogio=relogio, ids=ids).preparar_cards_ativos()

    with pytest.raises(RuntimeError, match="o outbox caiu"):
        _responder_com_o_outbox_fora_do_ar(fabrica, relogio, ids, card_ids[0])

    with fabrica() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids)
        card = sistema.cards.obter(card_ids[0])
        assert card is not None
        assert card.agenda is None  # a agenda nova foi desfeita junto
        assert sistema.revisoes.contar_novas_no_dia(sistema.parametros.dia_de_estudo(MEIO_DIA)) == 0
        assert sessao.execute(text("select count(*) from plataforma.outbox")).scalar_one() == 0


def test_o_tipo_do_evento_e_o_esperado_pelo_consumidor(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    with fabrica.begin() as sessao:
        card_ids = Sistema(sessao, relogio=relogio, ids=ids).preparar_cards_ativos()
    with fabrica.begin() as sessao:
        Sistema(sessao, relogio=relogio, ids=ids).responder(card_ids[0], Nota.ERREI)

    with fabrica() as sessao:
        tipos = sessao.execute(text("select tipo from plataforma.outbox")).scalars().all()

    assert tipos == ["pratica.revisao_registrada.v3"]


def test_o_aquecimento_sai_do_banco_e_conta_no_limite_do_dia(
    fabrica: sessionmaker[Session],
) -> None:
    relogio = RelogioFixo(MEIO_DIA)
    ids = GeradorDeIdsSequencial()
    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids, meta_de_novos=3)
        card_ids = sistema.preparar_cards_ativos()
        for card_id in card_ids:
            sistema.responder(card_id, Nota.FACIL)

    relogio.definir(MEIO_DIA.replace(day=3))
    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids)
        heap = sistema.cards.obter(card_ids[0])
        assert heap is not None
        assunto = ProporConceito(conceitos=sistema.conceitos, ids=ids).executar(nome="Heapsort")
        AprovarConceito(conceitos=sistema.conceitos).executar(conceito_id=assunto)
        [novo] = ProporCards(
            cards=sistema.cards, conceitos=sistema.consulta, ids=ids, relogio=relogio
        ).executar(
            conceito_id=assunto,
            cards=[CardProposto(frente="O que o heapsort usa?", verso="Um heap.")],
            origem=OrigemDoCard.DESPEJO,
        )
        AprovarCard(cards=sistema.cards, conceitos=sistema.consulta, relogio=relogio).executar(
            card_id=novo
        )
        LigarPrerequisito(
            prerequisitos=RepositorioDePrerequisitosPostgres(sessao), conceitos=sistema.conceitos
        ).executar(conceito_id=assunto, prerequisito_id=heap.conceito_id)

    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids)
        do_dia = sistema.iniciar_sessao()
        assert sorted(c.card_id for c in do_dia.aquecimento) == sorted(card_ids)
        sistema.responder(do_dia.aquecimento[0].card_id, Nota.BOM, aquecimento=True)

    with fabrica.begin() as sessao:
        sistema = Sistema(sessao, relogio=relogio, ids=ids)
        assert len(sistema.iniciar_sessao().aquecimento) == 2
        dia = sistema.parametros.dia_de_estudo(relogio.agora())
        assert sistema.revisoes.contar_aquecimentos_no_dia(dia) == 1
