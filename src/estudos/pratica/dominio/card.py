"""Agregado Card: uma pergunta de recuperação ligada a um conceito, com agenda de revisão."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime
from enum import StrEnum
from typing import Self

from estudos.compartilhado.instante import exigir_fuso
from estudos.compartilhado.raiz_de_agregado import RaizDeAgregado
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, OrigemDoCard, RevisaoId, VersaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoDesfeita, RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.conferencia import Parecer, Veredito
from estudos.pratica.dominio.conteudo import ConteudoDoCard, TipoDeCard
from estudos.pratica.dominio.erros import (
    CardNaoEstaAtivo,
    ParecerInvalido,
    RespostaNaoPodeSerDesfeita,
    TransicaoDeCardInvalida,
)
from estudos.pratica.dominio.revisao import AgendaAnterior, Revisao


class SituacaoDoCard(StrEnum):
    PROPOSTO = "proposto"
    ATIVO = "ativo"
    DESCARTADO = "descartado"
    SUSPENSO = "suspenso"
    """Aprovado e fora da revisão, sem ser apagado (ADR 0031)."""


class Aprovador(StrEnum):
    """Quem pôs o card na revisão (ADR 0042)."""

    RAFAEL = "rafael"
    LOTE = "lote"
    """O Rafael, aprovando de uma vez tudo o que esperava."""
    POLITICA = "politica"
    CONFERENCIA = "conferencia"
    """A política, depois do parecer de um segundo modelo (ADR 0046)."""


@dataclass(frozen=True)
class Aprovacao:
    """O rastro de uma entrada na revisão: quando, por quem e sob qual versão da política."""

    em: datetime
    por: Aprovador
    versao_da_politica: int | None = None


@dataclass(frozen=True)
class VersaoAnterior:
    """O que um card aprovado dizia antes de ser corrigido (ADR 0031)."""

    id: VersaoId
    card_id: CardId
    conteudo: ConteudoDoCard
    substituida_em: datetime


class Card(RaizDeAgregado):
    """Um card nasce proposto; só depois de aprovado pelo Rafael entra na revisão (ADR 0019).

    Um card "novo" é um card ativo que ainda nunca foi respondido (sem agenda).
    """

    def __init__(
        self,
        *,
        id: CardId,
        conceito_id: ConceitoId,
        conteudo: ConteudoDoCard,
        origem: OrigemDoCard,
        situacao: SituacaoDoCard,
        agenda: EstadoDeAgenda | None,
        criado_em: datetime,
        aprovacao: Aprovacao | None = None,
        retido_por: str | None = None,
        arquivado_em: datetime | None = None,
        aguarda_conferencia: bool = False,
        parecer: Parecer | None = None,
        modelo_declarado: str | None = None,
    ) -> None:
        super().__init__()
        self._id = id
        self._conceito_id = conceito_id
        self._conteudo = conteudo
        self._origem = origem
        self._situacao = situacao
        self._agenda = agenda
        self._criado_em = exigir_fuso(criado_em)
        self._aprovacao = aprovacao
        self._retido_por = retido_por
        self._arquivado_em = arquivado_em
        self._aguarda_conferencia = aguarda_conferencia
        self._parecer = parecer
        self._modelo_declarado = modelo_declarado

    @classmethod
    def propor(
        cls,
        *,
        id: CardId,
        conceito_id: ConceitoId,
        conteudo: ConteudoDoCard,
        origem: OrigemDoCard,
        criado_em: datetime,
        modelo_declarado: str | None = None,
    ) -> Self:
        return cls(
            id=id,
            conceito_id=conceito_id,
            conteudo=conteudo,
            origem=origem,
            situacao=SituacaoDoCard.PROPOSTO,
            agenda=None,
            criado_em=criado_em,
            modelo_declarado=modelo_declarado,
        )

    @property
    def id(self) -> CardId:
        return self._id

    @property
    def conceito_id(self) -> ConceitoId:
        return self._conceito_id

    @property
    def conteudo(self) -> ConteudoDoCard:
        return self._conteudo

    @property
    def tipo(self) -> TipoDeCard:
        return self._conteudo.tipo

    @property
    def origem(self) -> OrigemDoCard:
        return self._origem

    @property
    def situacao(self) -> SituacaoDoCard:
        return self._situacao

    @property
    def agenda(self) -> EstadoDeAgenda | None:
        return self._agenda

    @property
    def criado_em(self) -> datetime:
        return self._criado_em

    @property
    def aprovacao(self) -> Aprovacao | None:
        """Quando e por quem entrou na revisão. Cards anteriores à ADR 0042 não têm."""
        return self._aprovacao

    @property
    def retido_por(self) -> str | None:
        return self._retido_por

    @property
    def aguarda_conferencia(self) -> bool:
        """Proposto que ia entrar sozinho e espera o segundo modelo (ADR 0046)."""
        return self._aguarda_conferencia

    @property
    def parecer(self) -> Parecer | None:
        return self._parecer

    @property
    def modelo_declarado(self) -> str | None:
        """Quem escreveu o card, como o assistente se apresentou. Não há como comprovar."""
        return self._modelo_declarado

    @property
    def arquivado_em(self) -> datetime | None:
        return self._arquivado_em

    @property
    def arquivado(self) -> bool:
        """Guardado pelo Rafael: fora de tudo, sem mudar de situação (ADR 0045)."""
        return self._arquivado_em is not None

    @property
    def e_novo(self) -> bool:
        """Ativo, fora do Arquivo e nunca respondido."""
        return (
            self._situacao is SituacaoDoCard.ATIVO and not self.arquivado and self._agenda is None
        )

    def esta_vencido(self, *, agora: datetime, fim_do_dia_de_estudo: datetime) -> bool:
        """Ativo, já respondido alguma vez e com a agenda vencida (ADR 0020).

        Agenda por dia vence a partir da virada do dia de estudo em que cai, como no Anki:
        basta cair antes do fim do dia de estudo de hoje. Agenda por hora vence na hora exata.
        """
        exigir_fuso(agora)
        exigir_fuso(fim_do_dia_de_estudo)
        if self._situacao is not SituacaoDoCard.ATIVO or self.arquivado or self._agenda is None:
            return False
        if self._agenda.por_dia:
            return self._agenda.vence_em < fim_do_dia_de_estudo
        return self._agenda.vence_em <= agora

    def esta_aguardando(self, *, agora: datetime, fim_do_dia_de_estudo: datetime) -> bool:
        """Ainda vence hoje, mais tarde: agenda por hora entre agora e o fim do dia de estudo.

        É o card errado que volta em minutos. Agenda por dia nunca aguarda: se cai antes do
        fim do dia de estudo, já está vencida (ADR 0020).
        """
        exigir_fuso(agora)
        exigir_fuso(fim_do_dia_de_estudo)
        if self._situacao is not SituacaoDoCard.ATIVO or self.arquivado or self._agenda is None:
            return False
        if self._agenda.por_dia:
            return False
        return agora < self._agenda.vence_em < fim_do_dia_de_estudo

    def arquivar(self, instante: datetime) -> None:
        """Guarda o card. Nada é apagado e a situação não muda (ADR 0045)."""
        if self._situacao is SituacaoDoCard.DESCARTADO:
            raise TransicaoDeCardInvalida("Um card descartado não vai para o Arquivo.")
        if self._arquivado_em is None:
            self._arquivado_em = exigir_fuso(instante)

    def trazer_de_volta(self) -> None:
        """Volta à situação que tinha. O que já tinha sido respondido recomeça como novo."""
        if self._arquivado_em is None:
            raise TransicaoDeCardInvalida("O card não está no Arquivo.")
        self._arquivado_em = None
        self._agenda = None

    def aprovar(self, aprovacao: Aprovacao | None = None) -> None:
        self._exigir_proposto("aprovado")
        self._situacao = SituacaoDoCard.ATIVO
        self._aprovacao = aprovacao
        self._aguarda_conferencia = False

    def segurar(self, motivo: str) -> None:
        """A política deixa o card na fila e diz por quê."""
        self._exigir_proposto("segurado")
        self._retido_por = motivo
        self._aguarda_conferencia = False

    def aguardar_conferencia(self) -> None:
        """O card ia entrar sozinho: antes, um segundo modelo olha (ADR 0046)."""
        self._exigir_proposto("conferido")
        self._aguarda_conferencia = True

    def conferir(
        self,
        parecer: Parecer,
        *,
        conteudo: ConteudoDoCard | None,
        versao_id: VersaoId,
        versao_da_politica: int,
    ) -> VersaoAnterior | None:
        """Aplica o parecer. Se corrigiu, devolve o que o card dizia, para ser guardado."""
        self._exigir_proposto("conferido")
        if not self._aguarda_conferencia:
            raise TransicaoDeCardInvalida("O card não está esperando a conferência.")
        if parecer.veredito is Veredito.RETER:
            self._parecer = parecer
            self.segurar(f"Na conferência: {parecer.motivo}")
            return None
        anterior = None
        if parecer.veredito is Veredito.CORRIGIR:
            if conteudo is None:
                raise ParecerInvalido("Corrigir pede o texto corrigido.")
            anterior = VersaoAnterior(
                id=versao_id,
                card_id=self._id,
                conteudo=self._conteudo,
                substituida_em=parecer.em,
            )
            self._conteudo = conteudo
        self._parecer = parecer
        self.aprovar(
            Aprovacao(
                em=parecer.em,
                por=Aprovador.CONFERENCIA,
                versao_da_politica=versao_da_politica,
            )
        )
        return anterior

    def devolver_a_fila(self) -> None:
        """Desfaz a aprovação de um card que o Rafael ainda não respondeu."""
        self._exigir_fora_do_arquivo()
        if self._situacao is not SituacaoDoCard.ATIVO or self._agenda is not None:
            raise TransicaoDeCardInvalida("Só um card ativo e nunca respondido volta para a fila.")
        self._situacao = SituacaoDoCard.PROPOSTO
        self._aprovacao = None

    def descartar(self) -> None:
        self._exigir_proposto("descartado")
        self._situacao = SituacaoDoCard.DESCARTADO
        self._aguarda_conferencia = False

    def editar(self, *, conteudo: ConteudoDoCard) -> None:
        """O Rafael corrige a proposta antes de aprovar. Depois de aprovado, é `corrigir`."""
        self._exigir_proposto("editado")
        self._conteudo = conteudo
        # Ele assumiu o card: o segundo modelo não corrige o que o Rafael escreveu.
        self._aguarda_conferencia = False

    def suspender(self) -> None:
        """Tira da revisão. A agenda e o histórico ficam."""
        self._exigir_fora_do_arquivo()
        if self._situacao is not SituacaoDoCard.ATIVO:
            raise TransicaoDeCardInvalida(
                f"Só um card ativo pode ser suspenso (situação atual: {self._situacao.value})."
            )
        self._situacao = SituacaoDoCard.SUSPENSO

    def reativar(self) -> None:
        self._exigir_fora_do_arquivo()
        if self._situacao is not SituacaoDoCard.SUSPENSO:
            raise TransicaoDeCardInvalida(
                f"Só um card suspenso pode voltar (situação atual: {self._situacao.value})."
            )
        self._situacao = SituacaoDoCard.ATIVO

    def corrigir(
        self,
        *,
        conteudo: ConteudoDoCard,
        tratar_como_novo: bool,
        versao_id: VersaoId,
        instante: datetime,
    ) -> VersaoAnterior:
        """Corrige um card aprovado e devolve o que ele dizia, para ser guardado (ADR 0031).

        A agenda é mantida. "Tratar como novo" zera: o card volta a contar no limite de novos.
        """
        self._exigir_fora_do_arquivo()
        if self._situacao not in (SituacaoDoCard.ATIVO, SituacaoDoCard.SUSPENSO):
            raise TransicaoDeCardInvalida(
                f"Só um card aprovado pode ser corrigido (situação atual: {self._situacao.value})."
            )
        anterior = VersaoAnterior(
            id=versao_id,
            card_id=self._id,
            conteudo=self._conteudo,
            substituida_em=exigir_fuso(instante),
        )
        self._conteudo = conteudo
        if tratar_como_novo:
            self._agenda = None
        return anterior

    def responder(
        self,
        *,
        revisao_id: RevisaoId,
        nota: Nota,
        nova_agenda: EstadoDeAgenda,
        instante: datetime,
        dia_de_estudo: date,
        confianca: Confianca | None = None,
        aquecimento: bool = False,
    ) -> Revisao:
        """Registra a resposta: atualiza a agenda e guarda o evento RevisaoRegistrada.

        A confiança só é registrada: a agenda depende apenas da nota (ADR 0037).
        """
        if self.arquivado:
            raise CardNaoEstaAtivo("O card está no Arquivo. Traga de volta antes.")
        if self._situacao is not SituacaoDoCard.ATIVO:
            raise CardNaoEstaAtivo(
                f"Só um card ativo pode ser respondido (situação atual: {self._situacao.value})."
            )
        exigir_fuso(instante)
        era_nova = self._agenda is None
        agenda_anterior = AgendaAnterior(self._agenda)
        self._agenda = nova_agenda
        self._registrar_evento(
            RevisaoRegistrada(
                ocorreu_em=instante,
                card_id=self._id,
                conceito_id=self._conceito_id,
                nota=nota,
                dia_de_estudo=dia_de_estudo,
                era_nova=era_nova,
                confianca=confianca,
                revisao_id=revisao_id,
            )
        )
        return Revisao(
            id=revisao_id,
            card_id=self._id,
            conceito_id=self._conceito_id,
            nota=nota,
            revisada_em=instante,
            dia_de_estudo=dia_de_estudo,
            era_nova=era_nova,
            confianca=confianca,
            agenda_anterior=agenda_anterior,
            aquecimento=aquecimento,
        )

    def desfazer_resposta(self, revisao: Revisao, *, instante: datetime) -> Revisao:
        """Volta a agenda que o card tinha antes da resposta e devolve a revisão, anulada.

        Quem chama garante que é a última resposta (ADR 0032). A revisão não é apagada.
        """
        if revisao.card_id != self._id:
            raise RespostaNaoPodeSerDesfeita("A revisão é de outro card.")
        if revisao.anulada_em is not None:
            raise RespostaNaoPodeSerDesfeita("Esta resposta já foi desfeita.")
        if revisao.agenda_anterior is None:
            raise RespostaNaoPodeSerDesfeita(
                "Esta resposta é de antes de o desfazer existir e não pode ser desfeita."
            )
        if self.arquivado or self._situacao is not SituacaoDoCard.ATIVO:
            raise RespostaNaoPodeSerDesfeita("O card não está mais na revisão.")
        exigir_fuso(instante)
        self._agenda = revisao.agenda_anterior.agenda
        self._registrar_evento(
            RevisaoDesfeita(
                ocorreu_em=instante,
                revisao_id=revisao.id,
                card_id=self._id,
                conceito_id=self._conceito_id,
            )
        )
        return replace(revisao, anulada_em=instante)

    def _exigir_fora_do_arquivo(self) -> None:
        if self.arquivado:
            raise TransicaoDeCardInvalida("O card está no Arquivo. Traga de volta antes.")

    def _exigir_proposto(self, destino: str) -> None:
        self._exigir_fora_do_arquivo()
        if self._situacao is not SituacaoDoCard.PROPOSTO:
            raise TransicaoDeCardInvalida(
                f"Só um card proposto pode ser {destino} (situação atual: {self._situacao.value})."
            )
