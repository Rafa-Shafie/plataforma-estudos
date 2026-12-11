"""Fakes das portas da Ingestão e dos comandos que ela usa dos outros contextos."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import date

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    PropostaDeConceito,
)
from estudos.ingestao.dominio.despejo import Despejo
from estudos.pratica.contratos.card import (
    CardId,
    CardProposto,
    CardsPropostos,
    OrigemDoCard,
)


class RepositorioDeDespejosEmMemoria:
    def __init__(self) -> None:
        self.despejos: list[Despejo] = []

    def salvar(self, despejo: Despejo) -> None:
        self.despejos.append(despejo)

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Despejo]:
        no_periodo = [d for d in self.despejos if de <= d.dia_de_estudo <= ate]
        return sorted(no_periodo, key=lambda d: (d.registrado_em, d.id))

    def listar_dos_cards(self, card_ids: Collection[CardId]) -> Sequence[Despejo]:
        com_algum = [d for d in self.despejos if set(d.card_ids) & set(card_ids)]
        return sorted(com_algum, key=lambda d: (d.registrado_em, d.id))

    def obter_do_dia(self, *, dia_de_estudo: date, impressao: str) -> Despejo | None:
        return next(
            (
                despejo
                for despejo in self.despejos
                if despejo.dia_de_estudo == dia_de_estudo and despejo.impressao == impressao
            ),
            None,
        )


class ComandosDeConceitosAnotados:
    """Cumpre `ComandosDeConceitos` anotando o que foi proposto.

    `existentes` faz o papel dos conceitos que já estão na plataforma, pelo nome.
    """

    def __init__(self, ids: GeradorDeIds) -> None:
        self._ids = ids
        self.propostos: list[tuple[str, str | None, NivelDoConceito | None]] = []
        self.existentes: dict[str, ConceitoId] = {}

    def propor(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> ConceitoId:
        self.propostos.append((nome, area, nivel))
        return ConceitoId(self._ids.novo())

    def propor_sem_repetir(
        self, *, nome: str, area: str | None, nivel: NivelDoConceito | None = None
    ) -> PropostaDeConceito:
        if nome in self.existentes:
            return PropostaDeConceito(self.existentes[nome], nome, reaproveitado=True)
        conceito_id = self.propor(nome=nome, area=area, nivel=nivel)
        self.existentes[nome] = conceito_id
        return PropostaDeConceito(conceito_id, nome, reaproveitado=False)

    def aprovar(self, conceito_id: ConceitoId) -> None:
        raise AssertionError("o despejo nunca aprova")

    def descartar(self, conceito_id: ConceitoId) -> None:
        raise AssertionError("o despejo nunca descarta")


class ComandosDeCardsAnotados:
    """Cumpre `ComandosDeCards`. Frente "repetida" faz o papel de um card que já existe."""

    def __init__(self, ids: GeradorDeIds) -> None:
        self._ids = ids
        self.pedidos: list[tuple[ConceitoId, tuple[CardProposto, ...], OrigemDoCard]] = []

    def propor_sem_repetir(
        self,
        *,
        conceito_id: ConceitoId,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
    ) -> CardsPropostos:
        self.pedidos.append((conceito_id, tuple(cards), origem))
        return CardsPropostos(
            card_ids=tuple(CardId(self._ids.novo()) for c in cards if c.frente != "repetida"),
            frentes_repetidas=tuple(c.frente for c in cards if c.frente == "repetida"),
        )
