"""Monta o aquecimento e os avisos de uma sessão (ADR 0062). Só lê.

O aquecimento vem dos pré-requisitos diretos dos conceitos da fila. O foco não o filtra
(ADR 0059), e nada do Arquivo entra (ADR 0045).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.conhecimento.contratos.espaco import ConsultaDeEspacos, EspacoId
from estudos.conhecimento.contratos.prerequisito import ConsultaDePrerequisitos
from estudos.pratica.aplicacao.filas_dos_espacos import espacos_dos_conceitos
from estudos.pratica.aplicacao.portas import (
    RepositorioDeCards,
    RepositorioDeRevisoes,
    RepositorioDeTentativas,
)
from estudos.pratica.dominio.aquecimento import (
    MAXIMO_DE_CARDS_NO_AQUECIMENTO,
    MotivoDeAtencao,
    escolher_para_aquecer,
    motivo_de_atencao,
)
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.tentativa import SituacaoDaTentativa


@dataclass(frozen=True)
class Atencao:
    """Um pré-requisito do conceito do card que ainda não está firme. Avisa, não bloqueia."""

    conceito_id: ConceitoId
    nome: str
    motivo: MotivoDeAtencao


@dataclass(frozen=True)
class Aquecimento:
    cards: Sequence[Card]
    atencoes: Mapping[ConceitoId, tuple[Atencao, ...]]
    """Pelo conceito que depende, só os que têm algum aviso."""


class MontarAquecimento:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        revisoes: RepositorioDeRevisoes,
        tentativas: RepositorioDeTentativas,
        prerequisitos: ConsultaDePrerequisitos,
        conceitos: ConsultaDeConceitos,
        espacos: ConsultaDeEspacos,
    ) -> None:
        self._cards = cards
        self._revisoes = revisoes
        self._tentativas = tentativas
        self._prerequisitos = prerequisitos
        self._conceitos = conceitos
        self._espacos = espacos

    def executar(
        self, *, fila: Collection[Card], dia: date, espaco_id: EspacoId, ja_feitos: int
    ) -> Aquecimento:
        """`fila` são os cards da sessão; o que já está nela não se repete no aquecimento.

        O card vem só do espaço da sessão; o aviso vale para pré-requisito de qualquer um
        (ADR 0064). `ja_feitos` são os aquecimentos de hoje nesse espaço.
        """
        da_fila = {card.conceito_id for card in fila}
        ligacoes = [p for p in self._prerequisitos.ativas() if p.conceito_id in da_fila]
        if not ligacoes:
            return Aquecimento(cards=(), atencoes={})

        necessarios = list(dict.fromkeys(p.prerequisito_id for p in ligacoes))
        revisoes = self._revisoes.ultimas_dos_conceitos(necessarios)
        ultimas = {revisao.card_id: revisao for revisao in revisoes}

        ja_na_fila = {card.id for card in fila}
        espaco_do = espacos_dos_conceitos(
            necessarios, conceitos=self._conceitos, espacos=self._espacos
        )
        candidatos = [
            card
            for conceito_id in necessarios
            if espaco_do[conceito_id] == espaco_id
            for card in self._cards.listar_do_conceito(
                conceito_id=conceito_id, situacao=SituacaoDoCard.ATIVO
            )
            if card.id not in ja_na_fila
            and not card.arquivado
            and card.agenda is not None
            and card.id in ultimas
            and ultimas[card.id].dia_de_estudo != dia
        ]
        quantos = MAXIMO_DE_CARDS_NO_AQUECIMENTO - ja_feitos

        por_conceito = {
            revisao.conceito_id: revisao
            for revisao in sorted(revisoes, key=lambda r: (r.revisada_em, r.id))
        }
        com_tentativa = {
            tentativa.conceito_id
            for tentativa in self._tentativas.listar()
            if tentativa.situacao is SituacaoDaTentativa.CONFIRMADA
        }
        resumos = self._conceitos.resumos(necessarios)
        atencoes: dict[ConceitoId, list[Atencao]] = {}
        for ligacao in ligacoes:
            conceito_id = ligacao.prerequisito_id
            motivo = motivo_de_atencao(
                por_conceito.get(conceito_id), tem_tentativa=conceito_id in com_tentativa
            )
            if motivo is not None:
                atencoes.setdefault(ligacao.conceito_id, []).append(
                    Atencao(conceito_id, resumos[conceito_id].nome, motivo)
                )

        return Aquecimento(
            cards=escolher_para_aquecer(candidatos, ultimas, quantos=quantos),
            atencoes={
                conceito_id: tuple(sorted(lista, key=lambda a: a.nome.casefold()))
                for conceito_id, lista in atencoes.items()
            },
        )
