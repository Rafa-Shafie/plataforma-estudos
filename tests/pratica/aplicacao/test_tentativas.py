"""Os casos de uso do caderno de erros (ADR 0054), com fakes."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.erros import (
    ConceitoDescartado,
    ConceitoInexistente,
    ConceitoNaoAprovado,
    TentativaNaoEncontrada,
    TentativasDemais,
)
from estudos.pratica.aplicacao.tentativas import (
    ConfirmarTentativas,
    ConsultarTentativas,
    CorrigirTentativa,
    DescartarTentativa,
    DesfechoDaTentativa,
    PedidoDeTentativa,
    RegistrarTentativas,
    RestaurarTentativa,
)
from estudos.pratica.contratos.eventos import TentativaAnulada, TentativaConfirmada
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro
from estudos.pratica.dominio.erros import TentativaInvalida
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, PublicadorEmMemoria, RelogioFixo
from tests.pratica.aplicacao.cenario import SAO_PAULO
from tests.pratica.aplicacao.fakes import (
    ConsultaDeConceitosFalsa,
    RepositorioDeTentativasEmMemoria,
)

HEAP = ConceitoId(UUID(int=500))
FILA = ConceitoId(UUID(int=501))
# Meio-dia em São Paulo.
AGORA = datetime(2026, 12, 10, 15, 0, tzinfo=UTC)
HOJE = date(2026, 12, 10)


class Cenario:
    def __init__(self) -> None:
        ids = GeradorDeIdsSequencial()
        self.relogio = RelogioFixo(AGORA)
        self.publicador = PublicadorEmMemoria()
        self.tentativas = RepositorioDeTentativasEmMemoria()
        self.conceitos = ConsultaDeConceitosFalsa(ids)
        self.conceitos.definir(HEAP, SituacaoDeAprovacao.APROVADO, nome="Heap")
        self.conceitos.definir(FILA, SituacaoDeAprovacao.PROPOSTO, nome="Fila")
        parametros = ParametrosDeRevisao(
            meta_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        )
        self.registrar = RegistrarTentativas(
            tentativas=self.tentativas,
            conceitos=self.conceitos,
            ids=ids,
            relogio=self.relogio,
            calendario=parametros,
        )
        self.consultar = ConsultarTentativas(tentativas=self.tentativas, conceitos=self.conceitos)
        self.corrigir = CorrigirTentativa(tentativas=self.tentativas, conceitos=self.conceitos)
        self.confirmar = ConfirmarTentativas(
            tentativas=self.tentativas,
            conceitos=self.conceitos,
            publicador=self.publicador,
            relogio=self.relogio,
        )
        self.descartar = DescartarTentativa(
            tentativas=self.tentativas, publicador=self.publicador, relogio=self.relogio
        )
        self.restaurar = RestaurarTentativa(tentativas=self.tentativas)

    def anotar(self, questao: int = 1, **mudancas: Any) -> TentativaId:
        [registro] = self.registrar.executar([_pedido(questao, **mudancas)])
        return registro.tentativa.tentativa_id


def _pedido(questao: int = 1, **mudancas: Any) -> PedidoDeTentativa:
    campos: dict[str, Any] = {
        "fonte": Fonte.LISTA,
        "atividade": "Lista 2",
        "questao": questao,
        "conceito_id": HEAP,
        "acertou": False,
        "tipo_de_erro": TipoDeErro.LACUNA,
    }
    return PedidoDeTentativa(**{**campos, **mudancas})


def test_registrar_usa_o_dia_de_hoje_e_nao_publica_nada() -> None:
    cenario = Cenario()

    [registro] = cenario.registrar.executar([_pedido()])

    assert registro.desfecho is DesfechoDaTentativa.CRIADA
    assert registro.tentativa.feita_em == HOJE
    assert registro.tentativa.conceito == "Heap"
    assert cenario.publicador.eventos == []
    assert len(cenario.consultar.executar().propostas) == 1


def test_a_mesma_questao_nao_se_repete_e_a_descartada_nao_volta() -> None:
    cenario = Cenario()
    duas = cenario.anotar(2)
    cenario.descartar.executar(tentativa_id=duas)

    registros = cenario.registrar.executar([_pedido(1), _pedido(1), _pedido(2)])

    assert [r.desfecho for r in registros] == [
        DesfechoDaTentativa.CRIADA,
        DesfechoDaTentativa.JA_REGISTRADA,
        DesfechoDaTentativa.DESCARTADA,
    ]


def test_refazer_a_lista_outro_dia_e_outra_tentativa() -> None:
    cenario = Cenario()
    cenario.anotar(feita_em=HOJE - timedelta(days=7))

    [registro] = cenario.registrar.executar([_pedido()])

    assert registro.desfecho is DesfechoDaTentativa.CRIADA


@pytest.mark.parametrize(
    ("mudancas", "erro"),
    [
        ({"feita_em": HOJE + timedelta(days=1)}, TentativaInvalida),
        ({"conceito_id": ConceitoId(UUID(int=900))}, ConceitoInexistente),
        ({"atividade": " "}, TentativaInvalida),
    ],
)
def test_um_pedido_invalido_nao_deixa_meia_lista(
    mudancas: dict[str, Any], erro: type[Exception]
) -> None:
    cenario = Cenario()

    with pytest.raises(erro):
        cenario.registrar.executar([_pedido(1), _pedido(2, **mudancas)])

    assert cenario.tentativas.listar() == []


def test_conceito_descartado_nao_recebe_tentativa() -> None:
    cenario = Cenario()
    cenario.conceitos.definir(FILA, SituacaoDeAprovacao.DESCARTADO, nome="Fila")

    with pytest.raises(ConceitoDescartado):
        cenario.anotar(conceito_id=FILA)


def test_ha_um_teto_por_pedido() -> None:
    with pytest.raises(TentativasDemais):
        Cenario().registrar.executar([_pedido(n) for n in range(1, 62)])


def test_confirmar_exige_conceito_aprovado_e_e_tudo_ou_nada() -> None:
    cenario = Cenario()
    boa, pendente = cenario.anotar(1), cenario.anotar(2, conceito_id=FILA)

    with pytest.raises(ConceitoNaoAprovado):
        cenario.confirmar.executar([boa, pendente])

    assert cenario.publicador.eventos == []
    assert len(cenario.consultar.executar().propostas) == 2


def test_corrigir_e_confirmar_publica_o_que_ficou() -> None:
    cenario = Cenario()
    tentativa = cenario.anotar(conceito_id=FILA)

    cenario.corrigir.executar(
        tentativa_id=tentativa,
        conceito_id=HEAP,
        acertou=False,
        tipo_de_erro=TipoDeErro.DESCUIDO,
    )
    cenario.confirmar.executar([tentativa, tentativa])
    cenario.confirmar.executar([tentativa])

    [evento] = cenario.publicador.eventos
    assert isinstance(evento, TentativaConfirmada)
    assert (evento.conceito_id, evento.tipo_de_erro) == (HEAP, TipoDeErro.DESCUIDO)


def test_descartar_a_confirmada_publica_a_anulacao_e_restaurar_volta_a_esperar() -> None:
    cenario = Cenario()
    tentativa = cenario.anotar()
    cenario.confirmar.executar([tentativa])

    cenario.descartar.executar(tentativa_id=tentativa)

    assert isinstance(cenario.publicador.eventos[-1], TentativaAnulada)
    assert len(cenario.consultar.executar().descartadas) == 1

    cenario.restaurar.executar(tentativa_id=tentativa)

    assert [t.tentativa_id for t in cenario.consultar.executar().propostas] == [tentativa]


def test_consulta_traz_a_atividade_mais_recente_antes_e_conta_o_que_ficou_de_fora() -> None:
    cenario = Cenario()
    antiga = cenario.anotar(1, atividade="Lista 1", feita_em=HOJE - timedelta(days=3))
    segunda, primeira = cenario.anotar(2), cenario.anotar(1)

    propostas = cenario.consultar.executar().propostas

    assert [t.tentativa_id for t in propostas] == [primeira, segunda, antiga]
    assert cenario.consultar.executar(limite=1).ficaram_de_fora == 2


@pytest.mark.parametrize("acao", ["descartar", "restaurar"])
def test_tentativa_que_nao_existe(acao: str) -> None:
    with pytest.raises(TentativaNaoEncontrada):
        getattr(Cenario(), acao).executar(tentativa_id=TentativaId(UUID(int=900)))


def test_confirmar_o_que_nao_existe() -> None:
    with pytest.raises(TentativaNaoEncontrada):
        Cenario().confirmar.executar([TentativaId(UUID(int=900))])
