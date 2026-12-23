"""O aquecimento e a trava leve na sessão do dia (ADR 0062)."""

from __future__ import annotations

from datetime import timedelta

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.corrigir_aprovado import SuspenderCard
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.aquecimento import MotivoDeAtencao
from tests.pratica.aplicacao.cenario import Cenario


class Montado:
    """Um assunto com card novo, que precisa de uma base com cards já respondidos ontem."""

    def __init__(self, *notas: Nota, meta_de_novos: int = 1) -> None:
        self.cenario = Cenario(meta_de_novos=meta_de_novos)
        self.base = self.cenario.conceito(nome="Base")
        self.da_base: list[CardId] = []
        for numero, nota in enumerate(notas):
            card_id = self.cenario.card_ativo(self.base, frente=f"base {numero}")
            self.cenario.responder_card().executar(card_id=card_id, nota=nota)
            self.cenario.relogio.avancar(timedelta(minutes=1))
            self.da_base.append(card_id)
        self.cenario.relogio.avancar(timedelta(days=1))
        self.assunto = self.cenario.conceito(nome="Assunto")
        self.novo = self.cenario.card_ativo(self.assunto, frente="assunto")
        self.ligar(self.assunto, self.base)

    def ligar(self, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> None:
        self.cenario.prerequisitos.ligar(conceito_id, prerequisito_id)

    def aquecimento(self) -> list[CardId]:
        return [c.card_id for c in self.cenario.iniciar_sessao().executar().aquecimento]


def test_o_pre_requisito_ja_respondido_vem_antes_sem_entrar_na_fila() -> None:
    montado = Montado(Nota.FACIL)

    sessao = montado.cenario.iniciar_sessao().executar()

    assert [c.card_id for c in sessao.aquecimento] == montado.da_base
    assert [c.card_id for c in sessao.cards] == [montado.novo]


def test_os_respondidos_ha_mais_tempo_vem_primeiro() -> None:
    montado = Montado(Nota.FACIL, Nota.FACIL, Nota.FACIL)

    assert montado.aquecimento() == montado.da_base


def test_o_que_ja_esta_na_fila_nao_se_repete_no_aquecimento() -> None:
    # "Errei" volta em minutos: no dia seguinte está vencido e já vem na fila.
    montado = Montado(Nota.ERREI, Nota.FACIL)
    errado, facil = montado.da_base

    sessao = montado.cenario.iniciar_sessao().executar()

    assert [c.card_id for c in sessao.vencidos] == [errado]
    assert [c.card_id for c in sessao.aquecimento] == [facil]


def test_sao_no_maximo_cinco_por_dia_contando_os_ja_respondidos() -> None:
    montado = Montado(*[Nota.FACIL] * 7)
    primeiros = montado.aquecimento()
    assert len(primeiros) == 5

    for card_id in primeiros[:4]:
        montado.cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM, aquecimento=True)

    assert montado.aquecimento() == [primeiros[4]]


def test_sem_nada_na_fila_nao_ha_aquecimento() -> None:
    montado = Montado(Nota.FACIL)
    montado.cenario.responder_card().executar(card_id=montado.novo, nota=Nota.FACIL)

    assert montado.aquecimento() == []


def test_so_o_pre_requisito_direto() -> None:
    montado = Montado(Nota.FACIL)
    mais_abaixo = montado.cenario.conceito(nome="Mais abaixo")
    card_id = montado.cenario.card_ativo(mais_abaixo)
    montado.cenario.responder_card().executar(card_id=card_id, nota=Nota.FACIL)
    montado.ligar(montado.base, mais_abaixo)
    montado.cenario.relogio.avancar(timedelta(days=1))

    assert card_id not in montado.aquecimento()


def test_card_suspenso_ou_nunca_respondido_nao_aquece() -> None:
    montado = Montado(Nota.FACIL)
    SuspenderCard(cards=montado.cenario.cards).executar(card_id=montado.da_base[0])
    montado.cenario.card_ativo(montado.base, frente="nunca respondido")

    assert montado.aquecimento() == []


def test_avisa_do_pre_requisito_nunca_testado_e_do_que_errou() -> None:
    montado = Montado(Nota.ERREI)
    nunca = montado.cenario.conceito(nome="Nunca visto")
    montado.ligar(montado.assunto, nunca)

    [novo] = montado.cenario.iniciar_sessao().executar().novos

    assert [(a.nome, a.motivo) for a in novo.atencao] == [
        ("Base", MotivoDeAtencao.ERROU),
        ("Nunca visto", MotivoDeAtencao.NAO_TESTADO),
    ]


def test_pre_requisito_que_foi_bem_nao_gera_aviso() -> None:
    montado = Montado(Nota.BOM)

    [novo] = montado.cenario.iniciar_sessao().executar().novos

    assert novo.atencao == ()
