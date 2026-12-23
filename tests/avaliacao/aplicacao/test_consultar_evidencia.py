"""A consulta de evidência: lê o que Prática publicou e as ligações do Conhecimento (ADR 0062)."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from estudos.avaliacao.aplicacao.consultar_evidencia import ConsultarEvidencia
from estudos.avaliacao.dominio.evidencia import NivelDeEvidencia
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.contratos.prerequisito import LigacaoDePrerequisito
from estudos.pratica.contratos.nota import Nota
from tests.avaliacao.aplicacao.cenario import HEAP, TCP, Cenario
from tests.avaliacao.aplicacao.fakes import RepositorioDeResultadosEmMemoria, TentativasDoPublicador
from tests.fakes.comum import PublicadorEmMemoria

NOVO = ConceitoId(UUID(int=300))


class LigacoesFixas:
    def __init__(self, ligacoes: Sequence[LigacaoDePrerequisito]) -> None:
        self._ligacoes = ligacoes

    def ativas(self) -> Sequence[LigacaoDePrerequisito]:
        return self._ligacoes


def consultar(cenario: Cenario, *ligacoes: LigacaoDePrerequisito) -> ConsultarEvidencia:
    return ConsultarEvidencia(
        publicadas=cenario.revisoes,
        respostas=cenario.respostas,
        tentativas_publicadas=TentativasDoPublicador(PublicadorEmMemoria()),
        resultados=RepositorioDeResultadosEmMemoria(),
        conceitos=cenario.conceitos,
        prerequisitos=LigacoesFixas(ligacoes),
        relogio=cenario.relogio,
        calendario=cenario._calendario(),
    )


def test_cada_conceito_pedido_tem_um_nivel_e_a_resposta_desfeita_nao_conta() -> None:
    cenario = Cenario()
    cenario.responder(1, revisao=1)
    cenario.desfazer(1, revisao=1)
    cenario.responder(2, conceito=TCP)

    achados = consultar(cenario).dos_conceitos([HEAP, TCP, HEAP])

    assert [(a.conceito_id, a.evidencia.nivel) for a in achados] == [
        (HEAP, NivelDeEvidencia.NAO_TESTADO),
        (TCP, NivelDeEvidencia.POUCA),
    ]


def test_so_pre_requisito_com_errei_ou_dificil_entra_na_lista() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.ERREI, conceito=HEAP)
    cenario.responder(1, Nota.DIFICIL, conceito=HEAP)
    cenario.responder(2, Nota.ERREI, conceito=TCP)  # nada depende dele

    [achado] = consultar(
        cenario, LigacaoDePrerequisito(conceito_id=TCP, prerequisito_id=HEAP)
    ).prerequisitos_com_dificuldade()

    assert (achado.nome, achado.errei, achado.dificil, achado.base_para) == ("Heap", 1, 1, ("TCP",))


def test_sem_ligacao_nao_ha_lista() -> None:
    cenario = Cenario()
    cenario.responder(1, Nota.ERREI)

    assert consultar(cenario).prerequisitos_com_dificuldade() == []
