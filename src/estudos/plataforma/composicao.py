"""Raiz de composição: liga os casos de uso dos contextos às portas reais (ADR 0003 e ADR 0023).

É o único lugar que conhece Conhecimento e Prática ao mesmo tempo. A rota REST (e, na fatia 6,
a ferramenta MCP) pede uma transação, recebe os casos de uso prontos e usa só eles.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from estudos.compartilhado.evento import PublicadorDeEventos
from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.adaptadores.saida.repositorio_de_conceitos import (
    RepositorioDeConceitosPostgres,
)
from estudos.conhecimento.aplicacao.consulta_de_conceitos import ConsultaDeConceitosPeloRepositorio
from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import (
    AprovarConceito,
    DescartarConceito,
)
from estudos.conhecimento.aplicacao.listar_conceitos import ListarConceitos
from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.plataforma.configuracao import Configuracao
from estudos.plataforma.persistencia.outbox import PublicadorNoOutbox
from estudos.plataforma.persistencia.sessao import criar_engine, criar_fabrica_de_sessoes
from estudos.plataforma.relogio_e_ids import GeradorDeIdsAleatorios, RelogioDoSistema
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.adaptadores.saida.repositorio_de_revisoes import (
    RepositorioDeRevisoesPostgres,
)
from estudos.pratica.aplicacao.decidir_proposta_de_card import AprovarCard, DescartarCard
from estudos.pratica.aplicacao.iniciar_sessao import IniciarSessao
from estudos.pratica.aplicacao.listar_cards import ListarCards
from estudos.pratica.aplicacao.portas import Agendador, RepositorioDeCards, RepositorioDeRevisoes
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.aplicacao.responder_card import ResponderCard
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


@dataclass(frozen=True)
class Portas:
    """Tudo o que os casos de uso precisam de fora. Testes montam isto com fakes."""

    conceitos: RepositorioDeConceitos
    cards: RepositorioDeCards
    revisoes: RepositorioDeRevisoes
    publicador: PublicadorDeEventos
    agendador: Agendador
    relogio: Relogio
    ids: GeradorDeIds
    parametros: ParametrosDeRevisao


class CasosDeUso:
    """Os casos de uso dos dois contextos, ligados às mesmas portas (uma transação)."""

    def __init__(self, portas: Portas) -> None:
        self._portas = portas
        # Prática consulta Conhecimento só pela interface publicada em `contratos` (ADR 0005).
        self._consulta_de_conceitos = ConsultaDeConceitosPeloRepositorio(conceitos=portas.conceitos)

    # Conhecimento
    def propor_conceito(self) -> ProporConceito:
        return ProporConceito(conceitos=self._portas.conceitos, ids=self._portas.ids)

    def aprovar_conceito(self) -> AprovarConceito:
        return AprovarConceito(conceitos=self._portas.conceitos)

    def descartar_conceito(self) -> DescartarConceito:
        return DescartarConceito(conceitos=self._portas.conceitos)

    def listar_conceitos(self) -> ListarConceitos:
        return ListarConceitos(conceitos=self._portas.conceitos)

    # Prática
    def iniciar_sessao(self) -> IniciarSessao:
        return IniciarSessao(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def responder_card(self) -> ResponderCard:
        return ResponderCard(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            agendador=self._portas.agendador,
            publicador=self._portas.publicador,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def aprovar_card(self) -> AprovarCard:
        return AprovarCard(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    def descartar_card(self) -> DescartarCard:
        return DescartarCard(cards=self._portas.cards)

    def propor_cards(self) -> ProporCards:
        return ProporCards(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )

    def listar_cards(self) -> ListarCards:
        return ListarCards(cards=self._portas.cards)


class Aplicacao:
    """Abre uma transação do Postgres por requisição e entrega os casos de uso dela.

    Saiu do `with` sem erro: confirma. Saiu com erro: desfaz tudo (ADR 0022 e ADR 0023).
    """

    def __init__(
        self,
        *,
        fabrica: sessionmaker[Session],
        relogio: Relogio,
        ids: GeradorDeIds,
        agendador: Agendador,
        parametros: ParametrosDeRevisao,
        publicador_da_sessao: Callable[[Session], PublicadorDeEventos] = PublicadorNoOutbox,
    ) -> None:
        self._fabrica = fabrica
        self._relogio = relogio
        self._ids = ids
        self._agendador = agendador
        self._parametros = parametros
        self._publicador_da_sessao = publicador_da_sessao

    @contextmanager
    def transacao(self) -> Iterator[CasosDeUso]:
        with self._fabrica.begin() as sessao:
            yield CasosDeUso(
                Portas(
                    conceitos=RepositorioDeConceitosPostgres(sessao),
                    cards=RepositorioDeCardsPostgres(sessao),
                    revisoes=RepositorioDeRevisoesPostgres(sessao),
                    publicador=self._publicador_da_sessao(sessao),
                    agendador=self._agendador,
                    relogio=self._relogio,
                    ids=self._ids,
                    parametros=self._parametros,
                )
            )


def montar_aplicacao(configuracao: Configuracao) -> Aplicacao:
    """A aplicação de verdade: banco da configuração, relógio e acaso do sistema, FSRS."""
    return Aplicacao(
        fabrica=criar_fabrica_de_sessoes(criar_engine(configuracao.banco_url)),
        relogio=RelogioDoSistema(),
        ids=GeradorDeIdsAleatorios(),
        agendador=AgendadorFsrs(retencao_desejada=configuracao.retencao_desejada),
        parametros=configuracao.parametros_de_revisao(),
    )
