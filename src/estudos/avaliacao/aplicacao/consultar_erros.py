"""O caderno de erros visto pela Avaliação: o que se erra, onde e o que se repete (ADR 0054)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from estudos.avaliacao.aplicacao.atualizar_respostas import FOLGA_DE_LEITURA
from estudos.avaliacao.aplicacao.portas import (
    Calendario,
    RepositorioDeResultados,
    TentativaPublicada,
    TentativasPublicadas,
)
from estudos.avaliacao.dominio.padroes import (
    Resultado,
    inicio_da_janela,
    na_janela,
    padroes,
)
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.pratica.contratos.eventos import TentativaAnulada, TentativaConfirmada
from estudos.pratica.contratos.tentativa import TipoDeErro


@dataclass(frozen=True)
class ErrosDoTipo:
    tipo: TipoDeErro | None
    """Nada: errou e não disse o tipo."""
    erros: int


@dataclass(frozen=True)
class PadraoDeErro:
    tipo: TipoDeErro
    conceitos: tuple[str, ...]
    erros: int


@dataclass(frozen=True)
class ErrosDoConceito:
    conceito_id: ConceitoId
    nome: str
    questoes: int
    erros: int


@dataclass(frozen=True)
class CadernoDeErros:
    desde: date
    questoes: int
    erros: int
    tipos: tuple[ErrosDoTipo, ...]
    padroes: tuple[PadraoDeErro, ...]
    conceitos: tuple[ErrosDoConceito, ...]
    """Só os que têm erro, do que mais erra ao que menos erra."""


class AtualizarResultados:
    def __init__(
        self, *, publicadas: TentativasPublicadas, resultados: RepositorioDeResultados
    ) -> None:
        self._publicadas = publicadas
        self._resultados = resultados

    def executar(self) -> None:
        desde = max(0, self._resultados.ultima_posicao() - FOLGA_DE_LEITURA)
        publicadas = self._publicadas.a_partir_de(desde)
        self._resultados.registrar(
            [
                _resultado(p, p.evento)
                for p in publicadas
                if isinstance(p.evento, TentativaConfirmada)
            ]
        )
        for publicada in publicadas:
            if isinstance(publicada.evento, TentativaAnulada):
                self._resultados.anular(
                    publicada.evento.tentativa_id,
                    antes_de=publicada.posicao,
                    em=publicada.evento.ocorreu_em,
                )


class ConsultarErros:
    def __init__(
        self,
        *,
        publicadas: TentativasPublicadas,
        resultados: RepositorioDeResultados,
        conceitos: ConsultaDeConceitos,
        relogio: Relogio,
        calendario: Calendario,
    ) -> None:
        self._atualizar = AtualizarResultados(publicadas=publicadas, resultados=resultados)
        self._resultados = resultados
        self._conceitos = conceitos
        self._relogio = relogio
        self._calendario = calendario

    def executar(self) -> CadernoDeErros:
        self._atualizar.executar()
        hoje = self._calendario.dia_de_estudo(self._relogio.agora())
        recentes = na_janela(self._resultados.listar(), hoje)
        errados = [r for r in recentes if not r.acertou]
        resumos = self._conceitos.resumos({r.conceito_id for r in errados})
        nomes = {i: resumo.nome for i, resumo in resumos.items()}
        return CadernoDeErros(
            desde=inicio_da_janela(hoje),
            questoes=len(recentes),
            erros=len(errados),
            tipos=_por_tipo(errados),
            padroes=tuple(
                PadraoDeErro(
                    tipo=p.tipo,
                    conceitos=tuple(sorted(nomes.get(i, "?") for i in p.conceito_ids)),
                    erros=p.erros,
                )
                for p in padroes(recentes, hoje)
            ),
            conceitos=_por_conceito(recentes, nomes),
        )


def _resultado(publicada: TentativaPublicada, evento: TentativaConfirmada) -> Resultado:
    return Resultado(
        posicao=publicada.posicao,
        tentativa_id=evento.tentativa_id,
        conceito_id=evento.conceito_id,
        fonte=evento.fonte,
        acertou=evento.acertou,
        tipo_de_erro=evento.tipo_de_erro,
        confianca=evento.confianca,
        feita_em=evento.feita_em,
    )


def _por_tipo(errados: Sequence[Resultado]) -> tuple[ErrosDoTipo, ...]:
    tipos: tuple[TipoDeErro | None, ...] = (*TipoDeErro, None)
    contados = (ErrosDoTipo(t, sum(r.tipo_de_erro is t for r in errados)) for t in tipos)
    return tuple(c for c in contados if c.erros > 0)


def _por_conceito(
    recentes: Sequence[Resultado], nomes: dict[ConceitoId, str]
) -> tuple[ErrosDoConceito, ...]:
    linhas = []
    for conceito_id, nome in nomes.items():
        do_conceito = [r for r in recentes if r.conceito_id == conceito_id]
        linhas.append(
            ErrosDoConceito(
                conceito_id=conceito_id,
                nome=nome,
                questoes=len(do_conceito),
                erros=sum(not r.acertou for r in do_conceito),
            )
        )
    return tuple(sorted(linhas, key=lambda c: (-c.erros, c.nome.casefold())))
