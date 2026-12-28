"""Os exemplos da demonstração (ADR 0067) continuam entrando num Postgres de verdade."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from demonstracao.exemplos import (
    APROVADOS,
    ESPACO_DE_IDIOMA,
    PROPOSTOS,
    RelogioAjustavel,
    semear,
)
from sqlalchemy.orm import Session, sessionmaker

from estudos.avaliacao.dominio.progresso import Recorte
from estudos.conhecimento.contratos.conceito import SituacaoDeAprovacao
from estudos.plataforma.composicao import Aplicacao
from estudos.plataforma.configuracao import Configuracao
from estudos.plataforma.relogio_e_ids import GeradorDeIdsAleatorios
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs

pytestmark = pytest.mark.integracao

CONFIGURACAO = Configuracao(banco_url="nao-usado")
AGORA = datetime(2027, 3, 10, 15, 0, tzinfo=ZoneInfo(CONFIGURACAO.fuso))


def _aplicacao(fabrica: sessionmaker[Session], relogio: RelogioAjustavel) -> Aplicacao:
    return Aplicacao(
        fabrica=fabrica,
        relogio=relogio,
        ids=GeradorDeIdsAleatorios(),
        agendador=AgendadorFsrs(retencao_desejada=CONFIGURACAO.retencao_desejada),
        parametros=CONFIGURACAO.parametros_de_revisao(),
    )


def test_quem_abre_a_demonstracao_encontra_o_que_testar(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioAjustavel(AGORA)
    aplicacao = _aplicacao(fabrica, relogio)

    assert semear(aplicacao.transacao, relogio)

    assert relogio.agora() == AGORA
    with aplicacao.transacao() as casos:
        sessao = casos.iniciar_sessao().executar()
        assert sessao.vencidos
        assert sessao.novos
        assert {card.tipo for card in sessao.cards} == {
            "pergunta_resposta",
            "multipla_escolha",
            "termo",
        }
        idioma = next(e for e in casos.listar_espacos().executar() if e.nome == ESPACO_DE_IDIOMA)
        assert casos.iniciar_sessao().executar(espaco_id=idioma.espaco_id).cards
        listar = casos.listar_conceitos()
        assert len(listar.executar(situacao=SituacaoDeAprovacao.APROVADO)) == len(APROVADOS)
        assert len(listar.executar(situacao=SituacaoDeAprovacao.PROPOSTO)) == len(PROPOSTOS)
        assert casos.listar_cursos().executar()
        assert casos.consultar_fila().executar().itens
        assert casos.consultar_duvidas().executar().abertas
        progresso = casos.consultar_progresso().executar(recorte=Recorte.TUDO)
        assert progresso.volumes.ano.respostas > 0
        assert casos.consultar_erros().executar().padroes


def test_num_banco_com_dados_nao_escreve_de_novo(fabrica: sessionmaker[Session]) -> None:
    relogio = RelogioAjustavel(AGORA)
    aplicacao = _aplicacao(fabrica, relogio)
    assert semear(aplicacao.transacao, relogio)

    assert not semear(aplicacao.transacao, relogio)

    with aplicacao.transacao() as casos:
        aprovados = casos.listar_conceitos().executar(situacao=SituacaoDeAprovacao.APROVADO)
        assert len(aprovados) == len(APROVADOS)
