"""Quanto há de evidência em cada conceito e onde os pré-requisitos travam (ADR 0062).

Calculado na hora, a partir do que Prática publicou: nada vira campo do conceito (ADR 0033).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from estudos.avaliacao.aplicacao.atualizar_respostas import AtualizarRespostas
from estudos.avaliacao.aplicacao.consultar_erros import AtualizarResultados
from estudos.avaliacao.aplicacao.portas import (
    Calendario,
    RepositorioDeRespostas,
    RepositorioDeResultados,
    RevisoesPublicadas,
    TentativasPublicadas,
)
from estudos.avaliacao.dominio.evidencia import Evidencia, dificuldade, evidencia
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.conhecimento.contratos.prerequisito import ConsultaDePrerequisitos


@dataclass(frozen=True)
class EvidenciaDoConceito:
    conceito_id: ConceitoId
    evidencia: Evidencia


@dataclass(frozen=True)
class PrerequisitoComDificuldade:
    conceito_id: ConceitoId
    nome: str
    errei: int
    dificil: int
    base_para: tuple[str, ...]
    """Os conceitos que dependem diretamente dele."""


class ConsultarEvidencia:
    def __init__(
        self,
        *,
        publicadas: RevisoesPublicadas,
        respostas: RepositorioDeRespostas,
        tentativas_publicadas: TentativasPublicadas,
        resultados: RepositorioDeResultados,
        conceitos: ConsultaDeConceitos,
        prerequisitos: ConsultaDePrerequisitos,
        relogio: Relogio,
        calendario: Calendario,
    ) -> None:
        self._atualizar_respostas = AtualizarRespostas(publicadas=publicadas, respostas=respostas)
        self._atualizar_resultados = AtualizarResultados(
            publicadas=tentativas_publicadas, resultados=resultados
        )
        self._respostas = respostas
        self._resultados = resultados
        self._conceitos = conceitos
        self._prerequisitos = prerequisitos
        self._relogio = relogio
        self._calendario = calendario

    def dos_conceitos(self, conceito_ids: Sequence[ConceitoId]) -> Sequence[EvidenciaDoConceito]:
        """Uma por conceito pedido, na ordem; sem resposta nenhuma, "não testado"."""
        self._atualizar_respostas.executar()
        self._atualizar_resultados.executar()
        respostas, resultados = self._respostas.listar(), self._resultados.listar()
        return [
            EvidenciaDoConceito(i, evidencia(i, respostas, resultados))
            for i in dict.fromkeys(conceito_ids)
        ]

    def prerequisitos_com_dificuldade(self) -> Sequence[PrerequisitoComDificuldade]:
        """Do que mais teve "errei" e "difícil" ao que menos teve."""
        self._atualizar_respostas.executar()
        ligacoes = self._prerequisitos.ativas()
        if not ligacoes:
            return []
        respostas = self._respostas.listar()
        hoje = self._calendario.dia_de_estudo(self._relogio.agora())
        resumos = self._conceitos.resumos(
            {i for par in ligacoes for i in (par.conceito_id, par.prerequisito_id)}
        )
        achados = []
        for conceito_id in dict.fromkeys(par.prerequisito_id for par in ligacoes):
            medida = dificuldade(conceito_id, respostas, hoje)
            if medida.errei + medida.dificil == 0:
                continue
            dependentes = (
                resumos[par.conceito_id].nome
                for par in ligacoes
                if par.prerequisito_id == conceito_id
            )
            achados.append(
                PrerequisitoComDificuldade(
                    conceito_id=conceito_id,
                    nome=resumos[conceito_id].nome,
                    errei=medida.errei,
                    dificil=medida.dificil,
                    base_para=tuple(sorted(dependentes, key=str.casefold)),
                )
            )
        return sorted(achados, key=lambda a: (-(a.errei + a.dificil), -a.errei, a.nome.casefold()))
