"""Implementa a consulta publicada em `contratos` (ADR 0061)."""

from __future__ import annotations

from collections.abc import Collection, Mapping

from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from estudos.curriculo.contratos.curso import CursoId, CursoNoFoco


class ConsultaDeCursosPeloRepositorio:
    """Cumpre `ConsultaDeCursos`."""

    def __init__(self, *, cursos: RepositorioDeCursos) -> None:
        self._cursos = cursos

    def para_o_foco(self, curso_ids: Collection[CursoId]) -> Mapping[CursoId, CursoNoFoco]:
        achados = (self._cursos.obter(curso_id) for curso_id in curso_ids)
        return {
            curso.id: CursoNoFoco(
                curso_id=curso.id,
                nome=curso.dados.nome,
                conceito_ids=curso.conceitos_ligados(),
            )
            for curso in achados
            if curso is not None and not curso.removido and not curso.dados.so_acompanhar
        }
