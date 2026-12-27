"""Monta os casos de uso de Prática com fakes, para os testes ficarem curtos."""

from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.aprovacao_automatica import (
    AplicarPolitica,
    ConsultarAutomacao,
    MudarAprovacaoAutomatica,
)
from estudos.pratica.aplicacao.conferencia import DarParecer, ListarParaConferir
from estudos.pratica.aplicacao.consultar_revisoes import ConsultarRevisoes
from estudos.pratica.aplicacao.decidir_conceito_com_cards import (
    AprovarConceitoComCards,
    DescartarConceitoComCards,
)
from estudos.pratica.aplicacao.decidir_proposta_de_card import AprovarCard, DescartarCard
from estudos.pratica.aplicacao.desfazer_resposta import DesfazerResposta
from estudos.pratica.aplicacao.editar_card import EditarCard
from estudos.pratica.aplicacao.filas_dos_espacos import SepararPorEspaco
from estudos.pratica.aplicacao.iniciar_sessao import IniciarSessao
from estudos.pratica.aplicacao.listar_cards import ListarCards
from estudos.pratica.aplicacao.listar_propostas import ListarPropostas
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.aplicacao.propor_cards_sem_repetir import ProporCardsSemRepetir
from estudos.pratica.aplicacao.propor_conceito_com_cards import ProporConceitoComCards
from estudos.pratica.aplicacao.responder_card import ResponderCard
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, PublicadorEmMemoria, RelogioFixo
from tests.pratica.aplicacao.fakes import (
    AgendadorDeTeste,
    ConsultaDeConceitosFalsa,
    ConsultaDeCursosFalsa,
    ConsultaDeEspacosFalsa,
    FontesDosCardsEmMemoria,
    PrerequisitosFalsos,
    RepositorioDaPoliticaEmMemoria,
    RepositorioDeCardsEmMemoria,
    RepositorioDeMetasEmMemoria,
    RepositorioDeRevisoesEmMemoria,
    RepositorioDeTentativasEmMemoria,
    RepositorioDoFocoEmMemoria,
)

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
MEIO_DIA = datetime(2026, 12, 2, 12, 0, tzinfo=SAO_PAULO)


class Cenario:
    def __init__(self, *, meta_de_novos: int = 10, inicio: datetime = MEIO_DIA) -> None:
        self.relogio = RelogioFixo(inicio)
        self.ids = GeradorDeIdsSequencial()
        self.cards = RepositorioDeCardsEmMemoria()
        self.revisoes = RepositorioDeRevisoesEmMemoria()
        self.agendador = AgendadorDeTeste()
        self.politica = RepositorioDaPoliticaEmMemoria()
        self.foco = RepositorioDoFocoEmMemoria()
        self.cursos = ConsultaDeCursosFalsa()
        self.espacos = ConsultaDeEspacosFalsa()
        self.metas = RepositorioDeMetasEmMemoria()
        self.fontes = FontesDosCardsEmMemoria()
        self.prerequisitos = PrerequisitosFalsos()
        self.tentativas = RepositorioDeTentativasEmMemoria()
        self.conceitos = ConsultaDeConceitosFalsa(self.ids)
        self.publicador = PublicadorEmMemoria()
        self.parametros = ParametrosDeRevisao(
            meta_de_novos_por_dia=meta_de_novos,
            fuso=SAO_PAULO,
            virada_do_dia=time(3, 0),
        )

    def mudar_meta_de_novos(self, meta: int) -> None:
        """Os casos de uso são montados a cada chamada, então já enxergam a nova meta."""
        self.parametros = ParametrosDeRevisao(
            meta_de_novos_por_dia=meta,
            fuso=self.parametros.fuso,
            virada_do_dia=self.parametros.virada_do_dia,
        )

    # Casos de uso ligados aos fakes.
    def propor_cards(self) -> ProporCards:
        return ProporCards(
            cards=self.cards, conceitos=self.conceitos, ids=self.ids, relogio=self.relogio
        )

    def aplicar_politica(self) -> AplicarPolitica:
        return AplicarPolitica(
            cards=self.cards,
            conceitos=self.conceitos,
            comandos=self.conceitos,
            politica=self.politica,
            relogio=self.relogio,
        )

    def propor_cards_sem_repetir(self) -> ProporCardsSemRepetir:
        return ProporCardsSemRepetir(
            cards=self.cards,
            conceitos=self.conceitos,
            ids=self.ids,
            relogio=self.relogio,
            politica=self.aplicar_politica(),
        )

    def ligar_aprovacao_automatica(
        self, *, ligada: bool = True, conferencia: bool | None = None
    ) -> None:
        MudarAprovacaoAutomatica(politica=self.politica, relogio=self.relogio).executar(
            ligada=ligada, conferencia=conferencia
        )

    def consultar_automacao(self) -> ConsultarAutomacao:
        return ConsultarAutomacao(
            cards=self.cards,
            conceitos=self.conceitos,
            politica=self.politica,
            relogio=self.relogio,
        )

    def listar_para_conferir(self) -> ListarParaConferir:
        return ListarParaConferir(
            cards=self.cards,
            conceitos=self.conceitos,
            politica=self.politica,
            fontes=self.fontes,
        )

    def dar_parecer(self) -> DarParecer:
        return DarParecer(
            cards=self.cards,
            conceitos=self.conceitos,
            comandos=self.conceitos,
            politica=self.politica,
            ids=self.ids,
            relogio=self.relogio,
        )

    def aprovar_card(self) -> AprovarCard:
        return AprovarCard(cards=self.cards, conceitos=self.conceitos, relogio=self.relogio)

    def descartar_card(self) -> DescartarCard:
        return DescartarCard(cards=self.cards)

    def responder_card(self) -> ResponderCard:
        return ResponderCard(
            cards=self.cards,
            revisoes=self.revisoes,
            agendador=self.agendador,
            publicador=self.publicador,
            ids=self.ids,
            relogio=self.relogio,
            parametros=self.parametros,
        )

    def listar_cards(self) -> ListarCards:
        return ListarCards(cards=self.cards)

    def editar_card(self) -> EditarCard:
        return EditarCard(cards=self.cards)

    def aprovar_conceito_com_cards(self) -> AprovarConceitoComCards:
        return AprovarConceitoComCards(
            cards=self.cards,
            conceitos=self.conceitos,
            comandos=self.conceitos,
            relogio=self.relogio,
        )

    def descartar_conceito_com_cards(self) -> DescartarConceitoComCards:
        return DescartarConceitoComCards(cards=self.cards, comandos=self.conceitos)

    def propor_conceito_com_cards(self) -> ProporConceitoComCards:
        return ProporConceitoComCards(
            cards=self.cards,
            conceitos=self.conceitos,
            comandos=self.conceitos,
            ids=self.ids,
            relogio=self.relogio,
        )

    def listar_propostas(self) -> ListarPropostas:
        return ListarPropostas(cards=self.cards, conceitos=self.conceitos)

    def filas(self) -> SepararPorEspaco:
        return SepararPorEspaco(
            cards=self.cards,
            revisoes=self.revisoes,
            conceitos=self.conceitos,
            espacos=self.espacos,
            metas=self.metas,
            foco=self.foco,
            cursos=self.cursos,
            relogio=self.relogio,
            parametros=self.parametros,
        )

    def consultar_revisoes(self) -> ConsultarRevisoes:
        return ConsultarRevisoes(
            cards=self.cards,
            revisoes=self.revisoes,
            conceitos=self.conceitos,
            filas=self.filas(),
            relogio=self.relogio,
            parametros=self.parametros,
        )

    def iniciar_sessao(self) -> IniciarSessao:
        return IniciarSessao(
            filas=self.filas(),
            cards=self.cards,
            conceitos=self.conceitos,
            espacos=self.espacos,
            revisoes=self.revisoes,
            prerequisitos=self.prerequisitos,
            tentativas=self.tentativas,
            agendador=self.agendador,
            relogio=self.relogio,
            parametros=self.parametros,
        )

    def desfazer_resposta(self) -> DesfazerResposta:
        return DesfazerResposta(
            cards=self.cards,
            revisoes=self.revisoes,
            publicador=self.publicador,
            relogio=self.relogio,
        )

    # Atalhos para montar o ponto de partida do teste.
    def conceito(
        self,
        situacao: SituacaoDeAprovacao = SituacaoDeAprovacao.APROVADO,
        *,
        nome: str = "conceito",
        area: str | None = None,
    ) -> ConceitoId:
        conceito_id = ConceitoId(self.ids.novo())
        self.conceitos.definir(conceito_id, situacao, nome=nome, area=area)
        return conceito_id

    def cards_propostos(self, conceito_id: ConceitoId, *frentes: str) -> list[CardId]:
        return self.propor_cards().executar(
            conceito_id=conceito_id,
            cards=[CardProposto(frente=frente, verso="resposta") for frente in frentes],
            origem=OrigemDoCard.MANUAL,
        )

    def card_ativo(self, conceito_id: ConceitoId, frente: str = "pergunta?") -> CardId:
        """Propõe e aprova um card, como o Rafael faria na tela de aprovação."""
        [card_id] = self.propor_cards().executar(
            conceito_id=conceito_id,
            cards=[CardProposto(frente=frente, verso="resposta")],
            origem=OrigemDoCard.MANUAL,
        )
        self.aprovar_card().executar(card_id=card_id)
        return card_id
