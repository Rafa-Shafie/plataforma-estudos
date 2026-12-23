"""A ligação módulo ↔ conceito e o que dela vale para o foco (ADR 0061)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.curriculo.aplicacao.consultas import ConsultaDeCursosPeloRepositorio
from estudos.curriculo.aplicacao.cursos import (
    EditarCurso,
    LigarConceitos,
    RemoverCurso,
    RemoverModulo,
)
from estudos.curriculo.aplicacao.erros import ConceitoIndisponivel
from estudos.curriculo.contratos.curso import CursoId, ModuloId
from estudos.curriculo.dominio.curso import DadosDoCurso, OrigemDoCurso
from estudos.curriculo.dominio.erros import CursoSoAcompanha
from tests.curriculo.aplicacao.test_cursos import Mesa
from tests.pratica.aplicacao.fakes import ConsultaDeConceitosFalsa

UM, DOIS = ConceitoId(UUID(int=501)), ConceitoId(UUID(int=502))


def _mesa() -> tuple[Mesa, ConsultaDeConceitosFalsa, CursoId, ModuloId]:
    mesa = Mesa()
    conceitos = ConsultaDeConceitosFalsa(mesa.ids)
    for conceito_id in (UM, DOIS):
        conceitos.definir(conceito_id, SituacaoDeAprovacao.APROVADO)
    curso_id = mesa.criar()
    return mesa, conceitos, curso_id, mesa.modulo(curso_id, "HTTP")


def test_ligar_define_o_conjunto_e_o_foco_ve_so_o_que_esta_presente() -> None:
    mesa, conceitos, curso_id, http = _mesa()
    tcp = mesa.modulo(curso_id, "TCP")
    ligar = LigarConceitos(cursos=mesa.cursos, conceitos=conceitos)
    ligar.executar(curso_id=curso_id, modulo_id=http, conceito_ids=[UM, DOIS])
    ligar.executar(curso_id=curso_id, modulo_id=http, conceito_ids=[UM])
    ligar.executar(curso_id=curso_id, modulo_id=tcp, conceito_ids=[DOIS])
    consulta = ConsultaDeCursosPeloRepositorio(cursos=mesa.cursos)
    assert consulta.para_o_foco([curso_id])[curso_id].conceito_ids == {UM, DOIS}

    RemoverModulo(cursos=mesa.cursos, relogio=mesa.relogio).executar(
        curso_id=curso_id, modulo_id=tcp
    )
    assert consulta.para_o_foco([curso_id])[curso_id].conceito_ids == {UM}

    RemoverCurso(cursos=mesa.cursos, relogio=mesa.relogio).executar(curso_id=curso_id)
    assert consulta.para_o_foco([curso_id]) == {}


def test_conceito_descartado_ou_inexistente_nao_entra_mas_o_ja_ligado_fica() -> None:
    mesa, conceitos, curso_id, http = _mesa()
    ligar = LigarConceitos(cursos=mesa.cursos, conceitos=conceitos)
    ligar.executar(curso_id=curso_id, modulo_id=http, conceito_ids=[UM])
    conceitos.definir(UM, SituacaoDeAprovacao.DESCARTADO)

    ligar.executar(curso_id=curso_id, modulo_id=http, conceito_ids=[UM, DOIS])
    with pytest.raises(ConceitoIndisponivel):
        ligar.executar(curso_id=curso_id, modulo_id=http, conceito_ids=[ConceitoId(UUID(int=999))])


def test_so_acompanhar_nao_liga_nem_entra_em_foco() -> None:
    mesa, conceitos, curso_id, http = _mesa()
    EditarCurso(cursos=mesa.cursos).executar(
        curso_id=curso_id,
        dados=DadosDoCurso(nome="Redes", origem=OrigemDoCurso.AUTORAL, so_acompanhar=True),
    )

    with pytest.raises(CursoSoAcompanha):
        LigarConceitos(cursos=mesa.cursos, conceitos=conceitos).executar(
            curso_id=curso_id, modulo_id=http, conceito_ids=[UM]
        )
    assert ConsultaDeCursosPeloRepositorio(cursos=mesa.cursos).para_o_foco([curso_id]) == {}
