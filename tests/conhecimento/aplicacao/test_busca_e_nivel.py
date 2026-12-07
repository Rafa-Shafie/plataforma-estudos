"""Nível do conceito (ADR 0034) e busca por nome e área (ADR 0027)."""

from __future__ import annotations

import pytest

from estudos.conhecimento.aplicacao.comandos_de_conceitos import (
    ComandosDeConceitosPelosCasosDeUso,
)
from estudos.conhecimento.aplicacao.consulta_de_conceitos import (
    ConsultaDeConceitosPeloRepositorio,
)
from estudos.conhecimento.aplicacao.editar_conceito import EditarConceito
from estudos.conhecimento.aplicacao.listar_conceitos import ListarConceitos
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from tests.conhecimento.aplicacao.fakes import RepositorioDeConceitosEmMemoria
from tests.fakes.comum import GeradorDeIdsSequencial


class _Cenario:
    def __init__(self) -> None:
        self.conceitos = RepositorioDeConceitosEmMemoria()
        self.comandos = ComandosDeConceitosPelosCasosDeUso(
            conceitos=self.conceitos, ids=GeradorDeIdsSequencial()
        )
        self.consulta = ConsultaDeConceitosPeloRepositorio(conceitos=self.conceitos)

    def propor(self, nome: str, area: str | None = None) -> ConceitoId:
        return self.comandos.propor(nome=nome, area=area)

    def nomes(self, termo: str) -> list[str]:
        return [resumo.nome for resumo in self.consulta.buscar(termo)]


def test_o_nivel_e_opcional() -> None:
    cenario = _Cenario()

    conceito_id = cenario.propor("Heap")

    assert cenario.consulta.resumos([conceito_id])[conceito_id].nivel is None


def test_o_nivel_proposto_aparece_no_resumo_e_na_lista() -> None:
    cenario = _Cenario()

    conceito_id = cenario.comandos.propor(nome="Heap", area=None, nivel=NivelDoConceito.AVANCADO)

    resumo = cenario.consulta.resumos([conceito_id])[conceito_id]
    assert resumo.nivel is NivelDoConceito.AVANCADO
    [listado] = ListarConceitos(conceitos=cenario.conceitos).executar(
        situacao=SituacaoDeAprovacao.PROPOSTO
    )
    assert listado.nivel is NivelDoConceito.AVANCADO


def test_o_rafael_corrige_o_nivel_antes_de_aprovar() -> None:
    cenario = _Cenario()
    conceito_id = cenario.comandos.propor(nome="Heap", area=None, nivel=NivelDoConceito.AVANCADO)

    EditarConceito(conceitos=cenario.conceitos).executar(
        conceito_id=conceito_id, nome="Heap", area=None, nivel=NivelDoConceito.BASICO
    )

    assert cenario.consulta.resumos([conceito_id])[conceito_id].nivel is NivelDoConceito.BASICO


@pytest.mark.parametrize("termo", ["rotacao", "ROTAÇÃO", "  Rotação  em ", "arvores"])
def test_a_busca_ignora_acento_e_maiuscula_no_nome_e_na_area(termo: str) -> None:
    cenario = _Cenario()
    cenario.propor("Rotação em AVL", area="Árvores")
    cenario.propor("Tabela hash", area="Dados")

    assert cenario.nomes(termo) == ["Rotação em AVL"]


def test_todas_as_palavras_precisam_aparecer_no_nome_ou_na_area() -> None:
    cenario = _Cenario()
    cenario.propor("Rotação em AVL", area="Árvores")
    cenario.propor("Rotação de logs", area="Operação")

    assert cenario.nomes("rotação árvores") == ["Rotação em AVL"]


def test_a_busca_traz_propostos_e_aprovados_por_nome_e_nunca_os_descartados() -> None:
    cenario = _Cenario()
    cenario.propor("heap binário")
    cenario.comandos.aprovar(cenario.propor("Heap de memória"))
    cenario.comandos.descartar(cenario.propor("Heap antigo"))

    assert cenario.nomes("heap") == ["heap binário", "Heap de memória"]


def test_sem_termo_traz_todos_os_que_nao_foram_descartados() -> None:
    cenario = _Cenario()
    cenario.propor("Pilha")
    cenario.propor("Fila")

    assert cenario.nomes("   ") == ["Fila", "Pilha"]
