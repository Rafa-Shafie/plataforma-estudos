"""Fakes das portas de Prática e da consulta de Conhecimento."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from copy import copy
from dataclasses import replace
from datetime import date, datetime, timedelta
from uuid import UUID

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    PropostaDeConceito,
    ResumoDeConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.contratos.espaco import EspacoId, ResumoDeEspaco
from estudos.conhecimento.contratos.prerequisito import LigacaoDePrerequisito
from estudos.curriculo.contratos.curso import CursoId, CursoNoFoco
from estudos.pratica.aplicacao.portas import ResultadoDoEnvio
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.contratos.tentativa import TentativaId
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card, SituacaoDoCard, VersaoAnterior
from estudos.pratica.dominio.duvida import Duvida, DuvidaId
from estudos.pratica.dominio.foco import Foco
from estudos.pratica.dominio.lembrete import Aviso, InscricaoDeAviso, Lembrete
from estudos.pratica.dominio.politica_de_aprovacao import PoliticaDeAprovacao
from estudos.pratica.dominio.revisao import Revisao
from estudos.pratica.dominio.tentativa import Tentativa

INTERVALOS = {
    Nota.ERREI: timedelta(minutes=10),
    Nota.DIFICIL: timedelta(days=1),
    Nota.BOM: timedelta(days=3),
    Nota.FACIL: timedelta(days=7),
}


class AgendadorDeTeste:
    """Agendador simples e previsível. Guarda as chamadas para o teste conferir.

    Intervalos de um dia ou mais vencem por dia; os de minutos vencem na hora (ADR 0020).
    """

    def __init__(self) -> None:
        self.chamadas: list[tuple[EstadoDeAgenda | None, Nota, datetime]] = []

    def agendar(
        self,
        estado: EstadoDeAgenda | None,
        nota: Nota,
        instante: datetime,
    ) -> EstadoDeAgenda:
        self.chamadas.append((estado, nota, instante))
        return self._agenda_de(nota, instante)

    def previa(
        self, estado: EstadoDeAgenda | None, instante: datetime
    ) -> Mapping[Nota, EstadoDeAgenda]:
        """Não registra chamada: a prévia não grava nada, e os testes contam só `agendar`."""
        return {nota: self._agenda_de(nota, instante) for nota in Nota}

    @staticmethod
    def _agenda_de(nota: Nota, instante: datetime) -> EstadoDeAgenda:
        intervalo = INTERVALOS[nota]
        return EstadoDeAgenda(
            vence_em=instante + intervalo,
            por_dia=intervalo >= timedelta(days=1),
            dados_do_algoritmo=f"teste:{nota.value}",
        )


class RegraDeConhecimentoNoFake(Exception):
    """O fake recusou o comando como Conhecimento recusaria (ex.: aprovar o que não é proposto)."""


class ConsultaDeConceitosFalsa:
    """Cumpre `ConsultaDeConceitos` e `ComandosDeConceitos`. O teste decide cada conceito.

    Imita de Conhecimento só o que Prática precisa: um conceito muda só enquanto proposto.
    """

    def __init__(self, ids: GeradorDeIds) -> None:
        self._ids = ids
        self._conceitos: dict[ConceitoId, ResumoDeConceito] = {}

    def definir(
        self,
        conceito_id: ConceitoId,
        situacao: SituacaoDeAprovacao,
        *,
        nome: str = "conceito",
        area: str | None = None,
        nivel: NivelDoConceito | None = None,
    ) -> None:
        self._conceitos[conceito_id] = ResumoDeConceito(
            conceito_id=conceito_id, nome=nome, area=area, situacao=situacao, nivel=nivel
        )

    # ConsultaDeConceitos
    def situacao_do(self, conceito_id: ConceitoId) -> SituacaoDeAprovacao | None:
        resumo = self._conceitos.get(conceito_id)
        return None if resumo is None else resumo.situacao

    def resumos(
        self, conceito_ids: Collection[ConceitoId]
    ) -> Mapping[ConceitoId, ResumoDeConceito]:
        return {i: self._conceitos[i] for i in conceito_ids if i in self._conceitos}

    def propostos(self) -> Sequence[ResumoDeConceito]:
        propostos = [
            r for r in self._conceitos.values() if r.situacao is SituacaoDeAprovacao.PROPOSTO
        ]
        return sorted(propostos, key=lambda r: (r.nome.casefold(), r.conceito_id))

    def buscar(self, termo: str) -> Sequence[ResumoDeConceito]:
        # A regra de verdade (acentos, área, palavras) é testada em Conhecimento.
        achados = [
            r
            for r in self._conceitos.values()
            if r.situacao is not SituacaoDeAprovacao.DESCARTADO
            and termo.casefold() in r.nome.casefold()
        ]
        return sorted(achados, key=lambda r: (r.nome.casefold(), r.conceito_id))

    # ComandosDeConceitos
    def propor(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> ConceitoId:
        if not nome.strip():
            raise RegraDeConhecimentoNoFake("nome vazio")
        conceito_id = ConceitoId(self._ids.novo())
        self.definir(conceito_id, SituacaoDeAprovacao.PROPOSTO, nome=nome, area=area, nivel=nivel)
        return conceito_id

    def propor_sem_repetir(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> PropostaDeConceito:
        raise AssertionError("Prática não usa: quem reaproveita conceito é o despejo")

    def aprovar(self, conceito_id: ConceitoId) -> None:
        self._mudar(conceito_id, SituacaoDeAprovacao.APROVADO)

    def descartar(self, conceito_id: ConceitoId) -> None:
        self._mudar(conceito_id, SituacaoDeAprovacao.DESCARTADO)

    def _mudar(self, conceito_id: ConceitoId, destino: SituacaoDeAprovacao) -> None:
        resumo = self._conceitos.get(conceito_id)
        if resumo is None:
            raise RegraDeConhecimentoNoFake("conceito não existe")
        if resumo.situacao is not SituacaoDeAprovacao.PROPOSTO:
            raise RegraDeConhecimentoNoFake(f"conceito {resumo.situacao.value}")
        self.definir(conceito_id, destino, nome=resumo.nome, area=resumo.area, nivel=resumo.nivel)


class RepositorioDeCardsEmMemoria:
    def __init__(self) -> None:
        self._cards: dict[CardId, Card] = {}
        self._versoes: list[VersaoAnterior] = []

    def travar_propostas(self) -> None:
        pass  # não há concorrência em memória

    def guardar_versao(self, versao: VersaoAnterior) -> None:
        self._versoes.append(versao)

    def versoes_do_conceito(self, conceito_id: ConceitoId) -> Sequence[VersaoAnterior]:
        do_conceito = [
            v for v in self._versoes if self._cards[v.card_id].conceito_id == conceito_id
        ]
        return sorted(do_conceito, key=lambda v: (v.substituida_em, v.id))

    def obter(self, card_id: CardId) -> Card | None:
        return self._cards.get(card_id)

    def salvar(self, card: Card) -> None:
        self._cards[card.id] = card

    def todos(self) -> Sequence[Card]:
        return list(self._cards.values())

    def listar_vencidos(self, *, agora: datetime, fim_do_dia_de_estudo: datetime) -> Sequence[Card]:
        vencidos = [
            card
            for card in self._cards.values()
            if card.esta_vencido(agora=agora, fim_do_dia_de_estudo=fim_do_dia_de_estudo)
        ]
        return sorted(vencidos, key=lambda card: (_vence_em(card), card.id))

    def vencimentos_aguardando(
        self, *, agora: datetime, fim_do_dia_de_estudo: datetime
    ) -> Sequence[datetime]:
        return sorted(
            _vence_em(card)
            for card in self._cards.values()
            if card.esta_aguardando(agora=agora, fim_do_dia_de_estudo=fim_do_dia_de_estudo)
        )

    def listar_novos(self, *, limite: int) -> Sequence[Card]:
        novos = [card for card in self._cards.values() if card.e_novo]
        return sorted(novos, key=lambda card: (card.criado_em, card.id))[:limite]

    def listar_por_situacao(self, *, situacao: SituacaoDoCard) -> Sequence[Card]:
        na_situacao = self._na_situacao(situacao)
        return [card for card in na_situacao if not card.arquivado]

    def listar_do_conceito(
        self, *, conceito_id: ConceitoId, situacao: SituacaoDoCard
    ) -> Sequence[Card]:
        na_situacao = self._na_situacao(situacao)
        return [card for card in na_situacao if card.conceito_id == conceito_id]

    def listar_arquivados(self) -> Sequence[Card]:
        arquivados = [card for card in self._cards.values() if card.arquivado]
        return sorted(arquivados, key=lambda card: (card.criado_em, card.id))

    def _na_situacao(self, situacao: SituacaoDoCard) -> list[Card]:
        na_situacao = [card for card in self._cards.values() if card.situacao is situacao]
        return sorted(na_situacao, key=lambda card: (card.criado_em, card.id))


def _vence_em(card: Card) -> datetime:
    assert card.agenda is not None
    return card.agenda.vence_em


class RepositorioDaPoliticaEmMemoria:
    def __init__(self) -> None:
        self._politica = PoliticaDeAprovacao()

    def obter(self) -> PoliticaDeAprovacao:
        return self._politica

    def salvar(self, politica: PoliticaDeAprovacao) -> None:
        self._politica = politica


class FontesDosCardsEmMemoria:
    """De que texto cada card saiu. O teste preenche."""

    def __init__(self) -> None:
        self.textos_por_card: dict[CardId, str] = {}

    def textos(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        return {i: self.textos_por_card[i] for i in card_ids if i in self.textos_por_card}


class RepositorioDeRevisoesEmMemoria:
    def __init__(self) -> None:
        self.revisoes: list[Revisao] = []

    def registrar(self, revisao: Revisao) -> None:
        self.revisoes.append(revisao)

    def obter(self, revisao_id: RevisaoId) -> Revisao | None:
        return next((r for r in self.revisoes if r.id == revisao_id), None)

    def ultima_valida(self) -> Revisao | None:
        return max(self._validas(), key=lambda r: (r.revisada_em, r.id), default=None)

    def anular(self, revisao: Revisao) -> None:
        self.revisoes = [revisao if r.id == revisao.id else r for r in self.revisoes]

    def contar_aquecimentos_no_dia(self, dia_de_estudo: date) -> int:
        return sum(1 for r in self._validas() if r.aquecimento and r.dia_de_estudo == dia_de_estudo)

    def ultimas_dos_conceitos(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Revisao]:
        ultimas: dict[CardId, Revisao] = {}
        for revisao in sorted(self._validas(), key=lambda r: (r.revisada_em, r.id)):
            if revisao.conceito_id in conceito_ids:
                ultimas[revisao.card_id] = revisao
        return list(ultimas.values())

    def contar_novas_no_dia(self, dia_de_estudo: date) -> int:
        return sum(
            1
            for revisao in self._validas()
            if revisao.era_nova and revisao.dia_de_estudo == dia_de_estudo
        )

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Revisao]:
        no_periodo = [r for r in self._validas() if de <= r.dia_de_estudo <= ate]
        return sorted(no_periodo, key=lambda r: (r.revisada_em, r.id))

    def primeiro_dia_de_estudo(self) -> date | None:
        return min((r.dia_de_estudo for r in self._validas()), default=None)

    def _validas(self) -> list[Revisao]:
        return [r for r in self.revisoes if r.anulada_em is None]


class RepositorioDeDuvidasEmMemoria:
    """Guarda cópias, como o banco: mudar o objeto sem `salvar` não muda nada."""

    def __init__(self) -> None:
        self._duvidas: dict[DuvidaId, Duvida] = {}

    def travar(self) -> None:
        """Em memória não há concorrência."""

    def obter(self, duvida_id: DuvidaId) -> Duvida | None:
        duvida = self._duvidas.get(duvida_id)
        return None if duvida is None else copy(duvida)

    def salvar(self, duvida: Duvida) -> None:
        self._duvidas[duvida.id] = copy(duvida)

    def listar(self) -> Sequence[Duvida]:
        ordenadas = sorted(self._duvidas.values(), key=lambda d: (d.registrada_em, d.id))
        return [copy(d) for d in ordenadas]


class RepositorioDeTentativasEmMemoria:
    """Guarda cópias, como o banco: mudar o objeto sem `salvar` não muda nada."""

    def __init__(self) -> None:
        self._tentativas: dict[TentativaId, Tentativa] = {}

    def travar(self) -> None:
        """Em memória não há concorrência."""

    def obter(self, tentativa_id: TentativaId) -> Tentativa | None:
        tentativa = self._tentativas.get(tentativa_id)
        return None if tentativa is None else copy(tentativa)

    def salvar(self, tentativa: Tentativa) -> None:
        self._tentativas[tentativa.id] = copy(tentativa)

    def listar(self) -> Sequence[Tentativa]:
        ordenadas = sorted(
            self._tentativas.values(),
            key=lambda t: (t.questao.feita_em, t.questao.atividade, t.questao.numero, t.id),
        )
        return [copy(t) for t in ordenadas]


class RepositorioDoFocoEmMemoria:
    def __init__(self) -> None:
        self._foco = Foco()

    def obter(self) -> Foco:
        return self._foco

    def incluir(self, area: str) -> None:
        self._foco = replace(self._foco, areas=self._foco.areas | {area})

    def retirar(self, area: str) -> None:
        self._foco = replace(self._foco, areas=self._foco.areas - {area})

    def incluir_curso(self, curso_id: CursoId) -> None:
        self._foco = replace(self._foco, cursos=self._foco.cursos | {curso_id})

    def retirar_curso(self, curso_id: CursoId) -> None:
        self._foco = replace(self._foco, cursos=self._foco.cursos - {curso_id})


class RepositorioDeMetasEmMemoria:
    def __init__(self) -> None:
        self._metas: dict[EspacoId, int] = {}

    def obter(self) -> Mapping[EspacoId, int]:
        return dict(self._metas)

    def salvar(self, espaco_id: EspacoId, meta: int) -> None:
        self._metas[espaco_id] = meta


class ConsultaDeEspacosFalsa:
    """Começa só com o padrão. A regra de verdade é testada em Conhecimento."""

    def __init__(self) -> None:
        self.padrao = EspacoId(UUID(int=64_000))
        self._espacos = [ResumoDeEspaco(self.padrao, "Tecnologia", padrao=True)]
        self._areas: dict[str | None, EspacoId] = {}

    def criar(self, nome: str, *areas: str) -> EspacoId:
        espaco_id = EspacoId(UUID(int=64_000 + len(self._espacos)))
        self._espacos.append(ResumoDeEspaco(espaco_id, nome, padrao=False))
        self._areas.update(dict.fromkeys(areas, espaco_id))
        return espaco_id

    def listar(self) -> Sequence[ResumoDeEspaco]:
        return list(self._espacos)

    def das_areas(self, areas: Collection[str | None]) -> Mapping[str | None, EspacoId]:
        return {area: self._areas.get(area, self.padrao) for area in areas}


class ConsultaDeCursosFalsa:
    """O teste decide quais cursos existem e que conceitos têm."""

    def __init__(self) -> None:
        self.cursos: dict[CursoId, CursoNoFoco] = {}

    def definir(self, curso_id: CursoId, *conceitos: ConceitoId) -> None:
        self.cursos[curso_id] = CursoNoFoco(
            curso_id=curso_id, nome="curso", conceito_ids=frozenset(conceitos)
        )

    def para_o_foco(self, curso_ids: Collection[CursoId]) -> Mapping[CursoId, CursoNoFoco]:
        return {c: self.cursos[c] for c in curso_ids if c in self.cursos}


class RepositorioDeLembreteEmMemoria:
    def __init__(self) -> None:
        self._lembrete = Lembrete()
        self._inscricoes: dict[str, tuple[datetime, InscricaoDeAviso]] = {}

    def obter(self) -> Lembrete:
        return self._lembrete

    def salvar(self, lembrete: Lembrete) -> None:
        self._lembrete = lembrete

    def inscricoes(self) -> Sequence[InscricaoDeAviso]:
        ordenadas = sorted(self._inscricoes.values(), key=lambda i: (i[0], i[1].endereco))
        return tuple(inscricao for _, inscricao in ordenadas)

    def guardar_inscricao(self, inscricao: InscricaoDeAviso, *, em: datetime) -> None:
        self._inscricoes[inscricao.endereco] = (em, inscricao)

    def remover_inscricao(self, endereco: str) -> None:
        self._inscricoes.pop(endereco, None)


class EnviadorDeTeste:
    """Anota o que sairia. `respostas` diz o que o serviço responde para cada endereço."""

    def __init__(self, chave_publica: str | None = "chave-do-servidor") -> None:
        self.chave_publica = chave_publica
        self.enviados: list[tuple[str, Aviso]] = []
        self.respostas: dict[str, ResultadoDoEnvio] = {}

    def enviar(self, inscricao: InscricaoDeAviso, aviso: Aviso) -> ResultadoDoEnvio:
        resposta = self.respostas.get(inscricao.endereco, ResultadoDoEnvio.ENTREGUE)
        if resposta is ResultadoDoEnvio.ENTREGUE:
            self.enviados.append((inscricao.endereco, aviso))
        return resposta


class PrerequisitosFalsos:
    """O contrato que Conhecimento publica (ADR 0062), com as ligações dadas pelo teste."""

    def __init__(self) -> None:
        self._ligacoes: list[LigacaoDePrerequisito] = []

    def ligar(self, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> None:
        self._ligacoes.append(LigacaoDePrerequisito(conceito_id, prerequisito_id))

    def ativas(self) -> Sequence[LigacaoDePrerequisito]:
        return list(self._ligacoes)
