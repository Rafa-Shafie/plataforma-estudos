"""Os casos de uso do diário de dúvidas (ADR 0053), com fakes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.duvidas import (
    ConsultarDuvidas,
    DescartarDuvida,
    DesfechoDaDuvida,
    PedidoDeDuvida,
    ReabrirDuvida,
    RegistrarDuvidas,
    ResolverDuvida,
    RestaurarDuvida,
)
from estudos.pratica.aplicacao.erros import (
    ConceitoDescartado,
    ConceitoInexistente,
    DuvidaNaoEncontrada,
    DuvidasDemais,
)
from estudos.pratica.dominio.duvida import DuvidaId, OrigemDaDuvida
from estudos.pratica.dominio.erros import DuvidaInvalida
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.pratica.aplicacao.fakes import ConsultaDeConceitosFalsa, RepositorioDeDuvidasEmMemoria

HEAP = ConceitoId(UUID(int=500))


class Cenario:
    def __init__(self) -> None:
        ids = GeradorDeIdsSequencial()
        self.relogio = RelogioFixo(datetime(2026, 3, 10, 12, 0, tzinfo=UTC))
        self.duvidas = RepositorioDeDuvidasEmMemoria()
        self.conceitos = ConsultaDeConceitosFalsa(ids)
        self.conceitos.definir(HEAP, SituacaoDeAprovacao.APROVADO, nome="Heap")
        self.registrar = RegistrarDuvidas(
            duvidas=self.duvidas, conceitos=self.conceitos, ids=ids, relogio=self.relogio
        )
        self.consultar = ConsultarDuvidas(duvidas=self.duvidas, conceitos=self.conceitos)
        self.resolver = ResolverDuvida(duvidas=self.duvidas, relogio=self.relogio)
        self.reabrir = ReabrirDuvida(duvidas=self.duvidas)
        self.descartar = DescartarDuvida(duvidas=self.duvidas, relogio=self.relogio)
        self.restaurar = RestaurarDuvida(duvidas=self.duvidas)

    def anotar(self, pergunta: str, conceito: ConceitoId | None = None) -> DuvidaId:
        [registro] = self.registrar.executar([_pedido(pergunta, conceito)])
        self.relogio.avancar(timedelta(minutes=1))
        return registro.duvida.duvida_id


def _pedido(pergunta: str, conceito: ConceitoId | None = None) -> PedidoDeDuvida:
    return PedidoDeDuvida(pergunta=pergunta, origem_tipo=OrigemDaDuvida.CURSO, conceito_id=conceito)


def test_anota_aberta_com_o_nome_do_conceito() -> None:
    cenario = Cenario()

    [registro] = cenario.registrar.executar([_pedido("Por que um heap?", HEAP)])

    assert registro.desfecho is DesfechoDaDuvida.CRIADA
    assert registro.duvida.conceito == "Heap"
    diario = cenario.consultar.executar()
    assert [d.pergunta for d in diario.abertas] == ["Por que um heap?"]
    assert diario.resolvidas == ()


def test_a_mesma_pergunta_nao_se_repete_nem_no_mesmo_pedido() -> None:
    cenario = Cenario()
    cenario.anotar("Por que um heap?")

    registros = cenario.registrar.executar(
        [_pedido("por que heaps"), _pedido("O que é CORS?"), _pedido("o que é o CORS")]
    )

    assert [r.desfecho for r in registros] == [
        DesfechoDaDuvida.JA_REGISTRADA,
        DesfechoDaDuvida.CRIADA,
        DesfechoDaDuvida.JA_REGISTRADA,
    ]
    assert len(cenario.consultar.executar().abertas) == 2


def test_resolvida_continua_resolvida_quando_perguntam_de_novo() -> None:
    cenario = Cenario()
    duvida = cenario.anotar("Por que um heap?")
    cenario.resolver.executar(duvida_id=duvida, entendimento="Pela raiz.")

    [registro] = cenario.registrar.executar([_pedido("Por que um heap?")])

    assert registro.desfecho is DesfechoDaDuvida.JA_REGISTRADA
    assert registro.duvida.entendimento == "Pela raiz."
    assert cenario.consultar.executar().abertas == ()


def test_descartada_nao_volta_ate_ele_restaurar() -> None:
    cenario = Cenario()
    duvida = cenario.anotar("Por que um heap?")
    cenario.descartar.executar(duvida_id=duvida)

    [registro] = cenario.registrar.executar([_pedido("Por que um heap?")])

    assert registro.desfecho is DesfechoDaDuvida.DESCARTADA
    diario = cenario.consultar.executar()
    assert diario.abertas == ()
    assert [d.duvida_id for d in diario.descartadas] == [duvida]

    cenario.restaurar.executar(duvida_id=duvida)

    assert [d.duvida_id for d in cenario.consultar.executar().abertas] == [duvida]


def test_abertas_da_mais_nova_e_resolvidas_da_mais_recente() -> None:
    cenario = Cenario()
    a, b, c, d = (cenario.anotar(f"Pergunta {letra}?") for letra in ("aa", "bb", "cc", "dd"))
    cenario.resolver.executar(duvida_id=c)
    cenario.relogio.avancar(timedelta(minutes=1))
    cenario.resolver.executar(duvida_id=a)

    diario = cenario.consultar.executar()

    assert [x.duvida_id for x in diario.abertas] == [d, b]
    assert [x.duvida_id for x in diario.resolvidas] == [a, c]

    cenario.reabrir.executar(duvida_id=a)

    assert [x.duvida_id for x in cenario.consultar.executar().abertas] == [d, b, a]


def test_o_limite_diz_quantas_ficaram_de_fora() -> None:
    cenario = Cenario()
    for letra in ("aa", "bb", "cc"):
        cenario.anotar(f"Pergunta {letra}?")

    diario = cenario.consultar.executar(limite=1)

    assert len(diario.abertas) == 1
    assert diario.ficaram_de_fora == 2


@pytest.mark.parametrize(
    ("conceito", "erro"),
    [(ConceitoId(UUID(int=900)), ConceitoInexistente), (HEAP, ConceitoDescartado)],
)
def test_conceito_que_nao_vale_recusa_o_pedido_inteiro(
    conceito: ConceitoId, erro: type[Exception]
) -> None:
    cenario = Cenario()
    if erro is ConceitoDescartado:
        cenario.conceitos.definir(HEAP, SituacaoDeAprovacao.DESCARTADO, nome="Heap")

    with pytest.raises(erro):
        cenario.registrar.executar([_pedido("Uma boa?"), _pedido("Outra?", conceito)])

    assert cenario.duvidas.listar() == []


def test_um_pedido_invalido_nao_deixa_metade_anotada() -> None:
    cenario = Cenario()

    with pytest.raises(DuvidaInvalida):
        cenario.registrar.executar([_pedido("Uma boa?"), _pedido("  ")])

    assert cenario.duvidas.listar() == []


def test_ha_um_teto_por_pedido() -> None:
    with pytest.raises(DuvidasDemais):
        Cenario().registrar.executar([_pedido(f"Pergunta {n}?") for n in range(21)])


@pytest.mark.parametrize("acao", ["resolver", "reabrir", "descartar", "restaurar"])
def test_duvida_que_nao_existe(acao: str) -> None:
    with pytest.raises(DuvidaNaoEncontrada):
        getattr(Cenario(), acao).executar(duvida_id=DuvidaId(UUID(int=900)))
