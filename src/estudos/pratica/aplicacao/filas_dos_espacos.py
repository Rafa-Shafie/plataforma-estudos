"""A revisão do dia separada por espaço (ADR 0064).

É a conta única de vencidos, novos, meta e foco de cada espaço. A sessão, o seletor da PWA, o
lembrete e a consulta do MCP partem daqui, para dizerem todos o mesmo número.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime

from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.conhecimento.contratos.espaco import ConsultaDeEspacos, EspacoId, ResumoDeEspaco
from estudos.curriculo.contratos.curso import ConsultaDeCursos
from estudos.pratica.aplicacao.erros import EspacoInexistente
from estudos.pratica.aplicacao.foco import foco_do_momento
from estudos.pratica.aplicacao.portas import (
    RepositorioDeCards,
    RepositorioDeMetas,
    RepositorioDeRevisoes,
    RepositorioDoFoco,
)
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.meta_de_novos import META_INICIAL, quantos_novos, validar_meta
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


def espacos_dos_conceitos(
    conceito_ids: Collection[ConceitoId],
    *,
    conceitos: ConsultaDeConceitos,
    espacos: ConsultaDeEspacos,
) -> Mapping[ConceitoId, EspacoId]:
    """O conceito segue a sua área; sem área, é do espaço padrão."""
    resumos = conceitos.resumos(conceito_ids)
    areas = {i: resumos[i].area if i in resumos else None for i in conceito_ids}
    por_area = espacos.das_areas(set(areas.values()))
    return {conceito_id: por_area[area] for conceito_id, area in areas.items()}


@dataclass(frozen=True)
class FilaDoEspaco:
    espaco: ResumoDeEspaco
    meta: int
    vencidos: tuple[Card, ...]
    """Do vencimento mais antigo para o mais novo; nunca são cortados."""
    aguardando: tuple[Card, ...]
    """Ainda vencem hoje, mais tarde; o mais cedo primeiro."""
    novos: tuple[Card, ...]
    """Todos os nunca respondidos do espaço, do mais antigo (por criação)."""
    novos_em_foco: tuple[Card, ...]
    """Sem foco neste espaço, os mesmos de `novos` (ADR 0059)."""
    novos_hoje: int
    aquecimentos_hoje: int

    def novos_da_sessao(self, *, continuar: bool = False) -> tuple[Card, ...]:
        """Só os do foco, até a meta. Os de fora vêm um por vez se ele continuar (ADR 0059)."""
        quantos = quantos_novos(meta=self.meta, iniciados_hoje=self.novos_hoje, continuar=continuar)
        escolhidos = self.novos_em_foco[:quantos]
        if continuar and not escolhidos:
            return self.novos[:1]
        return escolhidos

    @property
    def para_revisar(self) -> int:
        return len(self.vencidos) + len(self.novos_da_sessao())


class SepararPorEspaco:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        revisoes: RepositorioDeRevisoes,
        conceitos: ConsultaDeConceitos,
        espacos: ConsultaDeEspacos,
        metas: RepositorioDeMetas,
        foco: RepositorioDoFoco,
        cursos: ConsultaDeCursos,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._cards = cards
        self._revisoes = revisoes
        self._conceitos = conceitos
        self._espacos = espacos
        self._metas = metas
        self._foco = foco
        self._cursos = cursos
        self._relogio = relogio
        self._parametros = parametros

    def executar(self) -> tuple[FilaDoEspaco, ...]:
        """A fila de cada espaço, na ordem do Rafael."""
        agora = self._relogio.agora()
        fim_do_dia = self._parametros.fim_do_dia_de_estudo(agora)
        dia = self._parametros.dia_de_estudo(agora)

        ativos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
        de_hoje = self._revisoes.listar_no_periodo(de=dia, ate=dia)
        foco = foco_do_momento(self._foco, self._cursos)

        conceito_ids = {c.conceito_id for c in ativos} | {r.conceito_id for r in de_hoje}
        resumos = self._conceitos.resumos(conceito_ids)
        espaco_do = espacos_dos_conceitos(
            conceito_ids | foco.conceitos, conceitos=self._conceitos, espacos=self._espacos
        )
        # Em que espaços há foco. Um curso em foco ainda sem conceito conta no padrão.
        com_foco = {espaco_do[conceito_id] for conceito_id in foco.conceitos}
        com_foco.update(self._espacos.das_areas(foco.areas).values())
        if foco.curso_vazio:
            com_foco.update(self._espacos.das_areas([None]).values())

        metas = self._metas.obter()
        filas = []
        for espaco in self._espacos.listar():
            meus = [c for c in ativos if espaco_do[c.conceito_id] == espaco.espaco_id]
            hoje = [r for r in de_hoje if espaco_do[r.conceito_id] == espaco.espaco_id]
            novos = tuple(c for c in meus if c.e_novo)
            filas.append(
                FilaDoEspaco(
                    espaco=espaco,
                    meta=_meta_de(espaco, metas, self._parametros),
                    vencidos=_por_vencimento(
                        c
                        for c in meus
                        if c.esta_vencido(agora=agora, fim_do_dia_de_estudo=fim_do_dia)
                    ),
                    aguardando=_por_vencimento(
                        c
                        for c in meus
                        if c.esta_aguardando(agora=agora, fim_do_dia_de_estudo=fim_do_dia)
                    ),
                    novos=novos,
                    novos_em_foco=novos
                    if espaco.espaco_id not in com_foco
                    else tuple(
                        c
                        for c in novos
                        if foco.inclui(
                            c.conceito_id,
                            resumos[c.conceito_id].area if c.conceito_id in resumos else None,
                        )
                    ),
                    novos_hoje=sum(1 for r in hoje if r.era_nova),
                    aquecimentos_hoje=sum(1 for r in hoje if r.aquecimento),
                )
            )
        return tuple(filas)

    def do_espaco(self, espaco_id: EspacoId | None) -> FilaDoEspaco:
        """A fila de um espaço; sem dizer qual, a do padrão."""
        for fila in self.executar():
            if fila.espaco.espaco_id == espaco_id or (espaco_id is None and fila.espaco.padrao):
                return fila
        assert espaco_id is not None, "sempre há um espaço padrão"
        raise EspacoInexistente(espaco_id)


@dataclass(frozen=True)
class RevisaoDoEspaco:
    espaco_id: EspacoId
    meta_de_novos: int
    para_revisar: int
    """Os vencidos e os novos que faltam para a meta, como na sessão."""


class ConsultarRevisaoDosEspacos:
    def __init__(self, *, filas: SepararPorEspaco) -> None:
        self._filas = filas

    def executar(self) -> tuple[RevisaoDoEspaco, ...]:
        return tuple(
            RevisaoDoEspaco(
                espaco_id=fila.espaco.espaco_id,
                meta_de_novos=fila.meta,
                para_revisar=fila.para_revisar,
            )
            for fila in self._filas.executar()
        )


class MudarMetaDoEspaco:
    def __init__(self, *, metas: RepositorioDeMetas, espacos: ConsultaDeEspacos) -> None:
        self._metas = metas
        self._espacos = espacos

    def executar(self, *, espaco_id: EspacoId, meta: int) -> None:
        if all(espaco.espaco_id != espaco_id for espaco in self._espacos.listar()):
            raise EspacoInexistente(espaco_id)
        self._metas.salvar(espaco_id, validar_meta(meta))


def soma_das_metas(
    metas: RepositorioDeMetas, espacos: ConsultaDeEspacos, parametros: ParametrosDeRevisao
) -> int:
    """Quantos cards novos por dia o Rafael quer ver ao todo."""
    guardadas = metas.obter()
    return sum(_meta_de(espaco, guardadas, parametros) for espaco in espacos.listar())


def _meta_de(
    espaco: ResumoDeEspaco, metas: Mapping[EspacoId, int], parametros: ParametrosDeRevisao
) -> int:
    inicial = parametros.meta_de_novos_por_dia if espaco.padrao else META_INICIAL
    return metas.get(espaco.espaco_id, inicial)


def _por_vencimento(cards: Iterable[Card]) -> tuple[Card, ...]:
    def quando(card: Card) -> tuple[datetime, CardId]:
        assert card.agenda is not None, "só card respondido vence"
        return card.agenda.vence_em, card.id

    return tuple(sorted(cards, key=quando))
