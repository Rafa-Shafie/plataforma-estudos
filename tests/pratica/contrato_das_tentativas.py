"""Contrato do repositório do caderno de erros (ADR 0054): o fake e o Postgres iguais."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeTentativas
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro
from estudos.pratica.dominio.tentativa import Questao, Tentativa
from tests.pratica.contrato_repositorios import BASE

DIA = date(2026, 12, 10)


def tentativa(
    numero: int, *, atividade: str = "Lista 2", questao: int = 1, dia: date = DIA
) -> Tentativa:
    return Tentativa(
        id=TentativaId(UUID(int=numero)),
        questao=Questao(Fonte.LISTA, atividade, questao, dia),
        conceito_id=ConceitoId(UUID(int=99)),
        acertou=False,
        tipo_de_erro=TipoDeErro.CONFUSAO,
        confianca=Confianca.SEGURO,
        registrada_em=BASE,
    )


def campos(t: Tentativa) -> tuple[object, ...]:
    return (
        t.id,
        t.questao,
        t.conceito_id,
        t.acertou,
        t.tipo_de_erro,
        t.confianca,
        t.registrada_em,
        t.confirmada_em,
        t.descartada_em,
    )


class ContratoDasTentativas:
    def test_guarda_e_devolve_todos_os_campos(self, tentativas: RepositorioDeTentativas) -> None:
        nova = tentativa(1)
        nova.confirmar(BASE + timedelta(days=1))
        nova.descartar(BASE + timedelta(days=2))

        tentativas.salvar(nova)
        achada = tentativas.obter(nova.id)

        assert achada is not None
        assert campos(achada) == campos(nova)

    def test_salvar_de_novo_atualiza_em_vez_de_duplicar(
        self, tentativas: RepositorioDeTentativas
    ) -> None:
        nova = tentativa(1)
        tentativas.salvar(nova)
        nova.corrigir(conceito_id=ConceitoId(UUID(int=7)), acertou=True, tipo_de_erro=None)
        tentativas.salvar(nova)

        [achada] = tentativas.listar()

        assert (achada.conceito_id.int, achada.acertou, achada.tipo_de_erro) == (7, True, None)

    def test_lista_por_dia_atividade_e_questao(self, tentativas: RepositorioDeTentativas) -> None:
        tentativas.travar()
        tentativas.salvar(tentativa(1, atividade="Lista B", questao=1))
        tentativas.salvar(tentativa(2, atividade="Lista A", questao=2))
        tentativas.salvar(tentativa(3, atividade="Lista A", questao=1))
        tentativas.salvar(tentativa(4, dia=DIA - timedelta(days=1)))

        assert [t.id.int for t in tentativas.listar()] == [4, 3, 2, 1]

    def test_o_que_nao_existe_volta_vazio(self, tentativas: RepositorioDeTentativas) -> None:
        assert tentativas.obter(TentativaId(UUID(int=7))) is None
        assert tentativas.listar() == []
