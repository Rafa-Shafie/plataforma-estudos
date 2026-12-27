"""Rotas REST de Prática (ADR 0010 e ADR 0023).

Só traduzem HTTP para os casos de uso e de volta: nenhuma regra de negócio mora aqui.
A transação de cada requisição é aberta na própria rota (`with transacao() as casos:`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from datetime import date, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.curriculo.contratos.curso import CursoId
from estudos.pratica.aplicacao.aprovacao_automatica import (
    AprovarTudoDaFila,
    ConsultarAutomacao,
    DesfazerLote,
    MudarAprovacaoAutomatica,
)
from estudos.pratica.aplicacao.arquivo import ArquivarAreas, ConsultarArquivo, TrazerDeVolta
from estudos.pratica.aplicacao.conferencia import (
    DarParecer,
    ListarParaConferir,
    ResultadoDoParecer,
)
from estudos.pratica.aplicacao.contar_cards_por_conceito import ContarCardsPorConceito
from estudos.pratica.aplicacao.corrigir_aprovado import (
    CorrigirCard,
    ListarSuspensos,
    ReativarCard,
    ReativarConceito,
    SuspenderCard,
    SuspenderConceito,
)
from estudos.pratica.aplicacao.decidir_conceito_com_cards import (
    AprovarConceitoComCards,
    DescartarConceitoComCards,
)
from estudos.pratica.aplicacao.decidir_proposta_de_card import AprovarCard, DescartarCard
from estudos.pratica.aplicacao.desfazer_resposta import DesfazerResposta
from estudos.pratica.aplicacao.editar_card import EditarCard
from estudos.pratica.aplicacao.erros import (
    AreaInexistente,
    CardNaoEncontrado,
    ConceitoComArquivados,
    ConceitoDescartado,
    ConceitoInexistente,
    ConceitoNaoAprovado,
    CursoSemFoco,
    DuvidaNaoEncontrada,
    DuvidasDemais,
    EspacoInexistente,
    InscricaoNaoEncontrada,
    LembreteIndisponivel,
    PedidoGrandeDemais,
    RespostaNaoEhAUltima,
    RevisaoNaoEncontrada,
    TentativaNaoEncontrada,
    TentativasDemais,
)
from estudos.pratica.aplicacao.filas_dos_espacos import (
    ConsultarRevisaoDosEspacos,
    MudarMetaDoEspaco,
)
from estudos.pratica.aplicacao.foco import (
    ConsultarFoco,
    PorAreaEmFoco,
    PorCursoEmFoco,
    TirarAreaDoFoco,
    TirarCursoDoFoco,
)
from estudos.pratica.aplicacao.iniciar_sessao import CardParaRevisar, IniciarSessao
from estudos.pratica.aplicacao.listar_cards import ListarCards
from estudos.pratica.aplicacao.listar_cards_do_conceito import ListarCardsDoConceito
from estudos.pratica.aplicacao.listar_propostas import ListarPropostas, PropostasDoConceito
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.aplicacao.propor_conceito_com_cards import ProporConceitoComCards
from estudos.pratica.aplicacao.responder_card import ResponderCard
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.aquecimento import MotivoDeAtencao
from estudos.pratica.dominio.card import SituacaoDoCard
from estudos.pratica.dominio.conferencia import Veredito
from estudos.pratica.dominio.conteudo import TipoDeCard
from estudos.pratica.dominio.erros import (
    CardNaoEstaAtivo,
    ConteudoDeCardInvalido,
    DadoPessoalNaDuvida,
    DadoPessoalNaTentativa,
    DuvidaInvalida,
    HoraDoLembreteInvalida,
    InscricaoInvalida,
    MetaDeNovosInvalida,
    ParecerInvalido,
    RespostaNaoPodeSerDesfeita,
    TentativaInvalida,
    TransicaoDeCardInvalida,
)

# Erro de regra → status HTTP. A plataforma monta a resposta (ADR 0023). Erro novo entra aqui.
ERROS_HTTP: Mapping[type[Exception], int] = {
    CardNaoEncontrado: 404,
    AreaInexistente: 404,
    CursoSemFoco: 404,
    EspacoInexistente: 404,
    MetaDeNovosInvalida: 422,
    RevisaoNaoEncontrada: 404,
    RespostaNaoEhAUltima: 409,
    RespostaNaoPodeSerDesfeita: 409,
    DuvidaNaoEncontrada: 404,
    DuvidasDemais: 422,
    DuvidaInvalida: 422,
    DadoPessoalNaDuvida: 422,
    TentativaNaoEncontrada: 404,
    TentativasDemais: 422,
    TentativaInvalida: 422,
    DadoPessoalNaTentativa: 422,
    InscricaoInvalida: 422,
    HoraDoLembreteInvalida: 422,
    LembreteIndisponivel: 409,
    InscricaoNaoEncontrada: 404,
    ConceitoInexistente: 404,
    ConceitoDescartado: 409,
    ConceitoNaoAprovado: 409,
    ConceitoComArquivados: 409,
    TransicaoDeCardInvalida: 409,
    CardNaoEstaAtivo: 409,
    ConteudoDeCardInvalido: 422,
    PedidoGrandeDemais: 422,
    ParecerInvalido: 422,
}


class CasosDeUsoDePratica(Protocol):
    """Os casos de uso que as rotas chamam. Quem os entrega é a raiz de composição."""

    def iniciar_sessao(self) -> IniciarSessao: ...

    def consultar_revisao_dos_espacos(self) -> ConsultarRevisaoDosEspacos: ...

    def mudar_meta_do_espaco(self) -> MudarMetaDoEspaco: ...

    def responder_card(self) -> ResponderCard: ...

    def desfazer_resposta(self) -> DesfazerResposta: ...

    def aprovar_card(self) -> AprovarCard: ...

    def descartar_card(self) -> DescartarCard: ...

    def propor_cards(self) -> ProporCards: ...

    def listar_cards(self) -> ListarCards: ...

    def listar_cards_do_conceito(self) -> ListarCardsDoConceito: ...

    def contar_cards_por_conceito(self) -> ContarCardsPorConceito: ...

    def editar_card(self) -> EditarCard: ...

    def aprovar_conceito_com_cards(self) -> AprovarConceitoComCards: ...

    def descartar_conceito_com_cards(self) -> DescartarConceitoComCards: ...

    def propor_conceito_com_cards(self) -> ProporConceitoComCards: ...

    def listar_propostas(self) -> ListarPropostas: ...

    def suspender_card(self) -> SuspenderCard: ...

    def reativar_card(self) -> ReativarCard: ...

    def suspender_conceito(self) -> SuspenderConceito: ...

    def reativar_conceito(self) -> ReativarConceito: ...

    def consultar_foco(self) -> ConsultarFoco: ...

    def por_area_em_foco(self) -> PorAreaEmFoco: ...

    def tirar_area_do_foco(self) -> TirarAreaDoFoco: ...

    def por_curso_em_foco(self) -> PorCursoEmFoco: ...

    def tirar_curso_do_foco(self) -> TirarCursoDoFoco: ...

    def corrigir_card(self) -> CorrigirCard: ...

    def listar_suspensos(self) -> ListarSuspensos: ...

    def consultar_automacao(self) -> ConsultarAutomacao: ...

    def mudar_aprovacao_automatica(self) -> MudarAprovacaoAutomatica: ...

    def aprovar_tudo_da_fila(self) -> AprovarTudoDaFila: ...

    def desfazer_lote(self) -> DesfazerLote: ...

    def consultar_arquivo(self) -> ConsultarArquivo: ...

    def arquivar_areas(self) -> ArquivarAreas: ...

    def trazer_de_volta(self) -> TrazerDeVolta: ...

    def listar_para_conferir(self) -> ListarParaConferir: ...

    def dar_parecer(self) -> DarParecer: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDePratica]]


class DetalhesDoCard(BaseModel):
    """Os campos de cada tipo de card (ADR 0056). Os que o tipo não usa ficam vazios."""

    alternativas: list[str] | None = None
    """Múltipla escolha: de 3 a 5 alternativas."""
    correta: int | None = None
    """Múltipla escolha: a posição (a partir de 0) da alternativa certa."""
    como_funciona: str | None = None
    """Termo: a segunda camada ("o que é" é o verso)."""
    onde_aparece: str | None = None
    """Termo: a terceira camada."""


def _detalhes_de_entrada(detalhes: DetalhesDoCard | None) -> dict[str, Any] | None:
    return None if detalhes is None else detalhes.model_dump(exclude_none=True)


class PreviaOut(BaseModel):
    """Quanto tempo cada nota deixaria o card sem vencer, em segundos (ADR 0032)."""

    errei: int
    dificil: int
    bom: int
    facil: int


class AtencaoOut(BaseModel):
    """Um pré-requisito do conceito do card que pede aviso (ADR 0062). Não bloqueia."""

    conceito_id: UUID
    nome: str
    motivo: MotivoDeAtencao


class CardParaRevisarOut(BaseModel):
    card_id: UUID
    conceito_id: UUID
    frente: str
    verso: str
    e_novo: bool
    previa: PreviaOut
    conceito: str
    tipo: TipoDeCard = TipoDeCard.PERGUNTA_RESPOSTA
    detalhes: DetalhesDoCard = Field(default_factory=DetalhesDoCard)
    atencao: list[AtencaoOut] = Field(default_factory=list)


class SessaoOut(BaseModel):
    """Os cards do dia: primeiro os vencidos, depois os novos que faltam para a meta.

    `novos_hoje` conta os cards novos já respondidos no dia; `ha_mais_novos` diz se dá para
    continuar além da meta (ADR 0048).

    `aguardando` conta os cards que ainda vencem hoje, mais tarde (os errados voltam em
    minutos); `proximo_vencimento` diz quando o primeiro deles vence (ADR 0024).
    """

    dia_de_estudo: date
    vencidos: list[CardParaRevisarOut]
    novos: list[CardParaRevisarOut]
    novos_hoje: int
    meta_de_novos: int
    ha_mais_novos: bool
    aguardando: int
    proximo_vencimento: datetime | None
    aquecimento: list[CardParaRevisarOut] = Field(
        description="Cards de pré-requisitos para antes da fila; pode ser pulado (ADR 0062)."
    )


class RevisaoDoEspacoOut(BaseModel):
    """A meta de um espaço e quantos cards a sessão dele traria agora (ADR 0064)."""

    espaco_id: UUID
    meta_de_novos: int
    para_revisar: int


class MetaDoEspacoIn(BaseModel):
    meta: int


class RespostaIn(BaseModel):
    nota: Nota
    confianca: Confianca | None = None
    """Marcada antes de revelar a resposta; fica vazia se o Rafael pulou (ADR 0037)."""
    aquecimento: bool = False
    """O card veio no aquecimento: conta no limite do dia (ADR 0062)."""


class RespostaOut(BaseModel):
    revisao_id: UUID
    """Guarde-o: é com ele que se desfaz esta resposta (ADR 0032)."""
    vence_em: datetime


class CardOut(BaseModel):
    id: UUID
    conceito_id: UUID
    frente: str
    verso: str
    origem: OrigemDoCard
    situacao: SituacaoDoCard
    criado_em: datetime
    tipo: TipoDeCard = TipoDeCard.PERGUNTA_RESPOSTA
    detalhes: DetalhesDoCard = Field(default_factory=DetalhesDoCard)


class CardDoConceitoOut(BaseModel):
    id: UUID
    frente: str
    verso: str
    situacao: SituacaoDoCard
    tipo: TipoDeCard = TipoDeCard.PERGUNTA_RESPOSTA
    detalhes: DetalhesDoCard = Field(default_factory=DetalhesDoCard)


class CardsPorConceitoOut(BaseModel):
    """Quantos cards ativos um conceito tem. Conceito sem card ativo não aparece."""

    conceito_id: UUID
    total: int


class CardsDoConceitoOut(BaseModel):
    """Os cards ativos e os propostos de um conceito; os outros são só contados (ADR 0030)."""

    cards: list[CardDoConceitoOut]
    suspensos: int
    arquivados: int


class CardNovoIn(BaseModel):
    frente: str
    verso: str


class CardsNovosIn(BaseModel):
    cards: list[CardNovoIn] = Field(min_length=1)


class CardsCriadosOut(BaseModel):
    ids: list[UUID]


class CardEditadoIn(BaseModel):
    frente: str
    verso: str
    detalhes: DetalhesDoCard | None = None
    """Vazio: os campos do tipo ficam como estão."""


class AutomacaoIn(BaseModel):
    ligada: bool
    conferencia: bool | None = None
    """Em branco, o segundo interruptor fica como está (ADR 0046)."""


class ConferenciaDaEntradaOut(BaseModel):
    veredito: Veredito
    motivo: str
    modelo: str
    antes_frente: str | None
    antes_verso: str | None


class EntradaAutomaticaOut(BaseModel):
    card_id: UUID
    conceito_id: UUID
    conceito: str
    area: str | None
    frente: str
    verso: str
    entrou_em: datetime
    conferencia: ConferenciaDaEntradaOut | None


class LoteAprovadoOut(BaseModel):
    aprovado_em: datetime
    nao_vistos: int


class AutomacaoOut(BaseModel):
    ligada: bool
    mudada_em: datetime | None
    entraram: list[EntradaAutomaticaOut]
    lote: LoteAprovadoOut | None
    conferencia: bool
    esperando_conferencia: int


class CardParaConferirOut(BaseModel):
    card_id: UUID
    conceito_id: UUID
    conceito: str
    area: str | None
    nivel: NivelDoConceito | None
    frente: str
    verso: str
    origem: OrigemDoCard
    modelo_declarado: str | None
    outras_frentes: list[str]
    texto_de_origem: str | None
    tipo: TipoDeCard = TipoDeCard.PERGUNTA_RESPOSTA
    detalhes: DetalhesDoCard = Field(default_factory=DetalhesDoCard)


class ParecerIn(BaseModel):
    card_id: UUID
    veredito: Veredito
    motivo: str = ""
    modelo: str
    frente: str | None = None
    verso: str | None = None


class ParecerOut(BaseModel):
    resultado: ResultadoDoParecer


class AprovarTudoIn(BaseModel):
    conceito_ids: list[UUID]
    card_ids: list[UUID]


class CardsDevolvidosOut(BaseModel):
    ids: list[UUID]


class CorrecaoIn(BaseModel):
    frente: str
    verso: str
    detalhes: DetalhesDoCard | None = None
    """Vazio: os campos do tipo ficam como estão."""
    tratar_como_novo: bool = False


class CardSuspensoOut(BaseModel):
    card_id: UUID
    conceito_id: UUID
    conceito: str
    area: str | None
    frente: str
    verso: str
    tipo: TipoDeCard = TipoDeCard.PERGUNTA_RESPOSTA
    detalhes: DetalhesDoCard = Field(default_factory=DetalhesDoCard)


class CardsAprovadosOut(BaseModel):
    ids: list[UUID]


class CardsDaAreaOut(BaseModel):
    area: str | None
    cards: int


class ArquivoOut(BaseModel):
    em_uso: list[CardsDaAreaOut]
    arquivadas: list[CardsDaAreaOut]


class AreasIn(BaseModel):
    areas: list[str | None] = Field(min_length=1)


class FocoOut(BaseModel):
    """As áreas e os cursos em foco. Os dois vazios: os cards novos vêm de todo lugar."""

    areas: list[str]
    cursos: list[UUID]


class CursoDoFocoIn(BaseModel):
    curso_id: UUID
    em_foco: bool


class AreaDoFocoIn(BaseModel):
    area: str
    em_foco: bool


class CardsMovidosOut(BaseModel):
    ids: list[UUID]


class PropostaNovaIn(BaseModel):
    """Um conceito novo e, se quiser, os cards dele. Tudo nasce proposto (ADR 0025)."""

    nome: str
    area: str | None = None
    nivel: NivelDoConceito | None = None
    cards: list[CardNovoIn] = Field(default_factory=list)


class PropostaCriadaOut(BaseModel):
    conceito_id: UUID
    card_ids: list[UUID]


class CardDaPropostaOut(BaseModel):
    id: UUID
    frente: str
    verso: str
    origem: OrigemDoCard
    criado_em: datetime
    retido_por: str | None = None
    """Por que a aprovação automática o deixou na fila."""
    aguarda_conferencia: bool = False
    tipo: TipoDeCard = TipoDeCard.PERGUNTA_RESPOSTA
    detalhes: DetalhesDoCard = Field(default_factory=DetalhesDoCard)


class PropostasDoConceitoOut(BaseModel):
    """Um conceito e os cards propostos dele. O conceito pode já estar aprovado."""

    conceito_id: UUID
    nome: str
    area: str | None
    nivel: NivelDoConceito | None
    situacao: SituacaoDeAprovacao
    cards: list[CardDaPropostaOut]


def _para_revisar(card: CardParaRevisar) -> CardParaRevisarOut:
    return CardParaRevisarOut(
        card_id=card.card_id,
        conceito_id=card.conceito_id,
        frente=card.frente,
        verso=card.verso,
        e_novo=card.e_novo,
        conceito=card.conceito,
        atencao=[
            AtencaoOut(conceito_id=a.conceito_id, nome=a.nome, motivo=a.motivo)
            for a in card.atencao
        ],
        tipo=TipoDeCard(card.tipo),
        detalhes=DetalhesDoCard.model_validate(card.detalhes),
        previa=PreviaOut(
            errei=_segundos(card.previa[Nota.ERREI]),
            dificil=_segundos(card.previa[Nota.DIFICIL]),
            bom=_segundos(card.previa[Nota.BOM]),
            facil=_segundos(card.previa[Nota.FACIL]),
        ),
    )


def _segundos(intervalo: timedelta) -> int:
    return round(intervalo.total_seconds())


def _propostas(propostas: PropostasDoConceito) -> PropostasDoConceitoOut:
    return PropostasDoConceitoOut(
        conceito_id=propostas.conceito_id,
        nome=propostas.nome,
        area=propostas.area,
        nivel=propostas.nivel,
        situacao=propostas.situacao,
        cards=[
            CardDaPropostaOut(
                id=card.card_id,
                frente=card.frente,
                verso=card.verso,
                origem=card.origem,
                criado_em=card.criado_em,
                retido_por=card.retido_por,
                aguarda_conferencia=card.aguarda_conferencia,
                tipo=TipoDeCard(card.tipo),
                detalhes=DetalhesDoCard.model_validate(card.detalhes),
            )
            for card in propostas.cards
        ],
    )


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Prática"])

    @router.get("/sessao")
    def iniciar_sessao(espaco_id: UUID | None = None, continuar: bool = False) -> SessaoOut:
        """Os cards do dia de um espaço; sem dizer qual, do padrão (ADR 0064).

        Vencidos nunca são cortados; a meta vale só para os novos.

        Com `continuar`, cumprida a meta vem mais um card novo (ADR 0048).
        """
        with transacao() as casos:
            sessao = casos.iniciar_sessao().executar(
                espaco_id=None if espaco_id is None else EspacoId(espaco_id), continuar=continuar
            )
        return SessaoOut(
            dia_de_estudo=sessao.dia_de_estudo,
            vencidos=[_para_revisar(card) for card in sessao.vencidos],
            novos=[_para_revisar(card) for card in sessao.novos],
            novos_hoje=sessao.novos_hoje,
            meta_de_novos=sessao.meta_de_novos,
            ha_mais_novos=sessao.ha_mais_novos,
            aguardando=sessao.aguardando,
            proximo_vencimento=sessao.proximo_vencimento,
            aquecimento=[_para_revisar(card) for card in sessao.aquecimento],
        )

    @router.get("/espacos/revisao")
    def consultar_revisao_dos_espacos() -> list[RevisaoDoEspacoOut]:
        """O que há para revisar em cada espaço, na ordem do Rafael."""
        with transacao() as casos:
            espacos = casos.consultar_revisao_dos_espacos().executar()
        return [RevisaoDoEspacoOut.model_validate(e, from_attributes=True) for e in espacos]

    @router.put("/espacos/{espaco_id}/meta", status_code=204)
    def mudar_meta_do_espaco(espaco_id: UUID, pedido: MetaDoEspacoIn) -> None:
        """Quantos cards novos por dia ele quer ver neste espaço; zero pausa os novos."""
        with transacao() as casos:
            casos.mudar_meta_do_espaco().executar(espaco_id=EspacoId(espaco_id), meta=pedido.meta)

    @router.post("/cards/{card_id}/resposta")
    def responder_card(card_id: UUID, resposta: RespostaIn) -> RespostaOut:
        """Registra a nota do Rafael e devolve quando o card vence de novo."""
        with transacao() as casos:
            resultado = casos.responder_card().executar(
                card_id=CardId(card_id),
                nota=resposta.nota,
                confianca=resposta.confianca,
                aquecimento=resposta.aquecimento,
            )
        return RespostaOut(revisao_id=resultado.revisao_id, vence_em=resultado.vence_em)

    @router.post("/revisoes/{revisao_id}/desfazer", status_code=204)
    def desfazer_resposta(revisao_id: UUID) -> None:
        """Desfaz a última resposta: a agenda anterior volta e a revisão fica anulada (ADR 0032).

        Só vale para a última resposta; qualquer outra volta 409.
        """
        with transacao() as casos:
            casos.desfazer_resposta().executar(revisao_id=RevisaoId(revisao_id))

    @router.get("/cards")
    def listar_cards(situacao: SituacaoDoCard) -> list[CardOut]:
        """Os cards numa situação, do mais antigo ao mais novo (ex.: os propostos, para aprovar)."""
        with transacao() as casos:
            cards = casos.listar_cards().executar(situacao=situacao)
        return [
            CardOut(
                id=card.card_id,
                conceito_id=card.conceito_id,
                frente=card.frente,
                verso=card.verso,
                origem=card.origem,
                situacao=card.situacao,
                criado_em=card.criado_em,
                tipo=TipoDeCard(card.tipo),
                detalhes=DetalhesDoCard.model_validate(card.detalhes),
            )
            for card in cards
        ]

    @router.post("/cards/{card_id}/aprovar", status_code=204)
    def aprovar_card(card_id: UUID) -> None:
        """Só entra na revisão um card aprovado, e só se o conceito dele já estiver aprovado."""
        with transacao() as casos:
            casos.aprovar_card().executar(card_id=CardId(card_id))

    @router.post("/cards/{card_id}/descartar", status_code=204)
    def descartar_card(card_id: UUID) -> None:
        """Só um card proposto pode ser descartado."""
        with transacao() as casos:
            casos.descartar_card().executar(card_id=CardId(card_id))

    @router.get("/cards-por-conceito")
    def contar_cards_por_conceito() -> list[CardsPorConceitoOut]:
        """O total de cards ativos de cada conceito, para a lista de Conceitos."""
        with transacao() as casos:
            totais = casos.contar_cards_por_conceito().executar()
        return [CardsPorConceitoOut(conceito_id=c, total=n) for c, n in totais.items()]

    @router.get("/conceitos/{conceito_id}/cards")
    def listar_cards_do_conceito(conceito_id: UUID) -> CardsDoConceitoOut:
        """Os cards de um conceito, do mais antigo ao mais novo (ADR 0030)."""
        with transacao() as casos:
            lista = casos.listar_cards_do_conceito().executar(conceito_id=ConceitoId(conceito_id))
        return CardsDoConceitoOut(
            cards=[
                CardDoConceitoOut(
                    id=card.card_id,
                    frente=card.frente,
                    verso=card.verso,
                    situacao=card.situacao,
                    tipo=TipoDeCard(card.tipo),
                    detalhes=DetalhesDoCard.model_validate(card.detalhes),
                )
                for card in lista.cards
            ],
            suspensos=lista.suspensos,
            arquivados=lista.arquivados,
        )

    @router.post("/conceitos/{conceito_id}/cards", status_code=201)
    def propor_cards(conceito_id: UUID, pedido: CardsNovosIn) -> CardsCriadosOut:
        """Propõe cards (origem `manual`) para um conceito. Eles nascem *propostos* (ADR 0019)."""
        with transacao() as casos:
            ids = casos.propor_cards().executar(
                conceito_id=ConceitoId(conceito_id),
                cards=[CardProposto(frente=c.frente, verso=c.verso) for c in pedido.cards],
                origem=OrigemDoCard.MANUAL,
            )
        return CardsCriadosOut(ids=list(ids))

    @router.put("/cards/{card_id}", status_code=204)
    def editar_card(card_id: UUID, pedido: CardEditadoIn) -> None:
        """Corrige frente e verso. Só enquanto o card está proposto (ADR 0024)."""
        with transacao() as casos:
            casos.editar_card().executar(
                card_id=CardId(card_id),
                frente=pedido.frente,
                verso=pedido.verso,
                detalhes=_detalhes_de_entrada(pedido.detalhes),
            )

    # --- aprovação automática (ADR 0042) ---

    @router.get("/automacao")
    def consultar_automacao() -> AutomacaoOut:
        """O interruptor, o que entrou sozinho nos últimos dias e o último lote."""
        with transacao() as casos:
            painel = casos.consultar_automacao().executar()
        return AutomacaoOut.model_validate(painel, from_attributes=True)

    @router.put("/automacao", status_code=204)
    def mudar_automacao(pedido: AutomacaoIn) -> None:
        """Liga ou desliga a aprovação automática e a conferência. O MCP não chega aqui."""
        with transacao() as casos:
            casos.mudar_aprovacao_automatica().executar(
                ligada=pedido.ligada, conferencia=pedido.conferencia
            )

    # --- conferência por um segundo modelo (ADR 0046) ---

    @router.get("/conferencia")
    def listar_para_conferir() -> list[CardParaConferirOut]:
        """O que espera o parecer, com o contexto que o conferente precisa."""
        with transacao() as casos:
            cards = casos.listar_para_conferir().executar()
        return [CardParaConferirOut.model_validate(c, from_attributes=True) for c in cards]

    @router.post("/conferencia")
    def dar_parecer(pedido: ParecerIn) -> ParecerOut:
        """Aplica o parecer de um card. Quem já não espera é ignorado."""
        with transacao() as casos:
            resultado = casos.dar_parecer().executar(
                card_id=CardId(pedido.card_id),
                veredito=pedido.veredito,
                motivo=pedido.motivo,
                modelo=pedido.modelo,
                frente=pedido.frente,
                verso=pedido.verso,
            )
        return ParecerOut(resultado=resultado)

    @router.post("/propostas/aprovar-tudo")
    def aprovar_tudo(pedido: AprovarTudoIn) -> CardsAprovadosOut:
        """Aprova de uma vez o que estava na tela."""
        with transacao() as casos:
            ids = casos.aprovar_tudo_da_fila().executar(
                conceito_ids=[ConceitoId(i) for i in pedido.conceito_ids],
                card_ids=[CardId(i) for i in pedido.card_ids],
            )
        return CardsAprovadosOut(ids=list(ids))

    @router.post("/propostas/desfazer-lote")
    def desfazer_lote() -> CardsDevolvidosOut:
        """Devolve à fila o que o último "aprovar tudo" aprovou e ainda não foi visto."""
        with transacao() as casos:
            ids = casos.desfazer_lote().executar()
        return CardsDevolvidosOut(ids=list(ids))

    # --- o que já foi aprovado (ADR 0031) ---

    @router.post("/cards/{card_id}/suspender", status_code=204)
    def suspender_card(card_id: UUID) -> None:
        """Tira um card ativo da revisão. Nada é apagado."""
        with transacao() as casos:
            casos.suspender_card().executar(card_id=CardId(card_id))

    @router.post("/cards/{card_id}/reativar", status_code=204)
    def reativar_card(card_id: UUID) -> None:
        """Devolve à revisão um card suspenso."""
        with transacao() as casos:
            casos.reativar_card().executar(card_id=CardId(card_id))

    @router.post("/conceitos/{conceito_id}/suspender")
    def suspender_conceito(conceito_id: UUID) -> CardsMovidosOut:
        """Tira da revisão todos os cards ativos do conceito, com volta (ADR 0060)."""
        with transacao() as casos:
            ids = casos.suspender_conceito().executar(conceito_id=ConceitoId(conceito_id))
        return CardsMovidosOut(ids=list(ids))

    @router.post("/conceitos/{conceito_id}/reativar")
    def reativar_conceito(conceito_id: UUID) -> CardsMovidosOut:
        """Devolve à revisão todos os cards suspensos do conceito, com a agenda que tinham."""
        with transacao() as casos:
            ids = casos.reativar_conceito().executar(conceito_id=ConceitoId(conceito_id))
        return CardsMovidosOut(ids=list(ids))

    @router.put("/cards/{card_id}/correcao", status_code=204)
    def corrigir_card(card_id: UUID, pedido: CorrecaoIn) -> None:
        """Corrige um card aprovado, guardando a versão anterior. A agenda é mantida."""
        with transacao() as casos:
            casos.corrigir_card().executar(
                card_id=CardId(card_id),
                frente=pedido.frente,
                verso=pedido.verso,
                detalhes=_detalhes_de_entrada(pedido.detalhes),
                tratar_como_novo=pedido.tratar_como_novo,
            )

    @router.get("/suspensos")
    def listar_suspensos() -> list[CardSuspensoOut]:
        """Os cards fora da revisão, com o conceito de cada um."""
        with transacao() as casos:
            suspensos = casos.listar_suspensos().executar()
        return [CardSuspensoOut.model_validate(c, from_attributes=True) for c in suspensos]

    # --- foco (ADR 0059) ---

    @router.get("/foco")
    def consultar_foco() -> FocoOut:
        """As áreas de onde saem os cards novos."""
        with transacao() as casos:
            foco = casos.consultar_foco().executar()
        return FocoOut(areas=list(foco.areas), cursos=list(foco.cursos))

    @router.put("/foco/curso", status_code=204)
    def mudar_foco_do_curso(pedido: CursoDoFocoIn) -> None:
        """Põe um curso em foco ou o tira dele."""
        with transacao() as casos:
            if pedido.em_foco:
                casos.por_curso_em_foco().executar(curso_id=CursoId(pedido.curso_id))
            else:
                casos.tirar_curso_do_foco().executar(curso_id=CursoId(pedido.curso_id))

    @router.put("/foco", status_code=204)
    def mudar_foco(pedido: AreaDoFocoIn) -> None:
        """Põe uma área em foco ou a tira dele."""
        with transacao() as casos:
            if pedido.em_foco:
                casos.por_area_em_foco().executar(area=pedido.area)
            else:
                casos.tirar_area_do_foco().executar(area=pedido.area)

    # --- o que está guardado (ADR 0045) ---

    @router.get("/arquivo")
    def consultar_arquivo() -> ArquivoOut:
        """Quantos cards há em cada área, fora e dentro do Arquivo."""
        with transacao() as casos:
            painel = casos.consultar_arquivo().executar()
        return ArquivoOut.model_validate(painel, from_attributes=True)

    @router.post("/arquivo")
    def arquivar(pedido: AreasIn) -> CardsMovidosOut:
        """Guarda as áreas escolhidas. Nada é apagado."""
        with transacao() as casos:
            ids = casos.arquivar_areas().executar(areas=pedido.areas)
        return CardsMovidosOut(ids=list(ids))

    @router.post("/arquivo/restaurar")
    def trazer_de_volta(pedido: AreasIn) -> CardsMovidosOut:
        """Tira do Arquivo. O que já tinha sido respondido recomeça como novo."""
        with transacao() as casos:
            ids = casos.trazer_de_volta().executar(areas=pedido.areas)
        return CardsMovidosOut(ids=list(ids))

    # --- conceito e cards de uma vez (ADR 0025) ---

    @router.get("/propostas")
    def listar_propostas() -> list[PropostasDoConceitoOut]:
        """O que espera a decisão do Rafael: conceitos propostos e cards propostos, por conceito."""
        with transacao() as casos:
            propostas = casos.listar_propostas().executar()
        return [_propostas(item) for item in propostas]

    @router.post("/propostas", status_code=201)
    def propor_conceito_com_cards(pedido: PropostaNovaIn) -> PropostaCriadaOut:
        """Propõe um conceito com os cards dele (origem `manual`), tudo ou nada."""
        with transacao() as casos:
            criado = casos.propor_conceito_com_cards().executar(
                nome=pedido.nome,
                area=pedido.area,
                nivel=pedido.nivel,
                cards=[CardProposto(frente=c.frente, verso=c.verso) for c in pedido.cards],
                origem=OrigemDoCard.MANUAL,
            )
        return PropostaCriadaOut(conceito_id=criado.conceito_id, card_ids=list(criado.card_ids))

    @router.post("/conceitos/{conceito_id}/aprovar-com-cards")
    def aprovar_conceito_com_cards(conceito_id: UUID) -> CardsAprovadosOut:
        """Aprova o conceito (se ainda proposto) e todos os cards propostos dele, de uma vez."""
        with transacao() as casos:
            ids = casos.aprovar_conceito_com_cards().executar(conceito_id=ConceitoId(conceito_id))
        return CardsAprovadosOut(ids=list(ids))

    @router.post("/conceitos/{conceito_id}/descartar", status_code=204)
    def descartar_conceito(conceito_id: UUID) -> None:
        """Descarta o conceito proposto e, junto, os cards propostos dele (ADR 0025).

        Conceito aprovado nunca é descartado nem apagado (ADR 0011).
        """
        with transacao() as casos:
            casos.descartar_conceito_com_cards().executar(conceito_id=ConceitoId(conceito_id))

    return router
