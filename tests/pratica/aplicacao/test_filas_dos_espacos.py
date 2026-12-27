"""Um espaço não compete com o outro: fila, meta, foco e aquecimento próprios (ADR 0064)."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.curriculo.contratos.curso import CursoId
from estudos.pratica.aplicacao.erros import EspacoInexistente
from estudos.pratica.aplicacao.filas_dos_espacos import (
    ConsultarRevisaoDosEspacos,
    MudarMetaDoEspaco,
)
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.erros import MetaDeNovosInvalida
from tests.pratica.aplicacao.cenario import Cenario


class Mesa:
    """Oito cards novos de Redes e, mais recentes, oito de Inglês, que é outro espaço."""

    def __init__(self) -> None:
        self.cenario = Cenario(meta_de_novos=3)
        self.ingles = self.cenario.espacos.criar("Inglês", "Inglês", "Gramática")
        self.tecnologia = self.cenario.espacos.padrao
        self.tcp = self.cenario.conceito(nome="TCP", area="Redes")
        self.conectivos = self.cenario.conceito(nome="Conectivos", area="Inglês")
        self.de_redes = [self.cenario.card_ativo(self.tcp, f"rede {i}") for i in range(8)]
        self.de_ingles = [self.cenario.card_ativo(self.conectivos, f"word {i}") for i in range(8)]

    def novos(self, espaco_id: EspacoId | None, *, continuar: bool = False) -> list[CardId]:
        sessao = self.cenario.iniciar_sessao().executar(espaco_id=espaco_id, continuar=continuar)
        return [card.card_id for card in sessao.novos]

    def responder(
        self, *card_ids: CardId, nota: Nota = Nota.BOM, aquecimento: bool = False
    ) -> None:
        for card_id in card_ids:
            self.cenario.responder_card().executar(
                card_id=card_id, nota=nota, aquecimento=aquecimento
            )

    def mudar_meta(self, espaco_id: EspacoId, meta: int) -> None:
        MudarMetaDoEspaco(metas=self.cenario.metas, espacos=self.cenario.espacos).executar(
            espaco_id=espaco_id, meta=meta
        )

    def painel(self) -> list[tuple[int, int]]:
        espacos = ConsultarRevisaoDosEspacos(filas=self.cenario.filas()).executar()
        return [(e.meta_de_novos, e.para_revisar) for e in espacos]


def test_cada_sessao_so_tem_cards_do_seu_espaco_com_a_sua_meta() -> None:
    mesa = Mesa()

    assert mesa.novos(mesa.tecnologia) == mesa.de_redes[:3]
    assert mesa.novos(mesa.ingles) == mesa.de_ingles[:5]  # espaço novo começa com 5
    assert mesa.novos(None) == mesa.de_redes[:3]  # sem dizer qual, o padrão


def test_responder_num_espaco_nao_gasta_a_meta_do_outro() -> None:
    mesa = Mesa()

    mesa.responder(*mesa.de_ingles[:5])

    ingles = mesa.cenario.iniciar_sessao().executar(espaco_id=mesa.ingles)
    assert (ingles.novos, ingles.novos_hoje, ingles.meta_de_novos) == ((), 5, 5)
    assert ingles.ha_mais_novos
    assert mesa.novos(mesa.ingles, continuar=True) == [mesa.de_ingles[5]]
    assert mesa.novos(mesa.tecnologia) == mesa.de_redes[:3]


def test_vencidos_e_os_que_voltam_hoje_ficam_no_seu_espaco() -> None:
    mesa = Mesa()
    mesa.responder(mesa.de_ingles[0])
    mesa.cenario.relogio.avancar(timedelta(days=30))
    mesa.responder(mesa.de_redes[0], nota=Nota.ERREI)

    ingles = mesa.cenario.iniciar_sessao().executar(espaco_id=mesa.ingles)
    tecnologia = mesa.cenario.iniciar_sessao().executar(espaco_id=mesa.tecnologia)

    assert [c.card_id for c in ingles.vencidos] == mesa.de_ingles[:1]
    assert (ingles.aguardando, ingles.proximo_vencimento) == (0, None)
    assert tecnologia.vencidos == ()
    assert tecnologia.aguardando == 1
    assert tecnologia.proximo_vencimento is not None


def test_meta_zero_pausa_os_novos_e_nao_os_vencidos() -> None:
    mesa = Mesa()
    mesa.responder(mesa.de_ingles[0])
    mesa.mudar_meta(mesa.ingles, 0)
    mesa.cenario.relogio.avancar(timedelta(days=30))

    sessao = mesa.cenario.iniciar_sessao().executar(espaco_id=mesa.ingles)

    assert (len(sessao.vencidos), sessao.novos) == (1, ())


def test_a_meta_vale_para_espaco_que_existe_e_dentro_do_limite() -> None:
    mesa = Mesa()

    mesa.mudar_meta(mesa.tecnologia, 1)
    assert mesa.painel() == [(1, 1), (5, 5)]

    with pytest.raises(MetaDeNovosInvalida):
        mesa.mudar_meta(mesa.ingles, -1)
    with pytest.raises(EspacoInexistente):
        mesa.mudar_meta(EspacoId(UUID(int=999)), 5)
    with pytest.raises(EspacoInexistente):
        mesa.novos(EspacoId(UUID(int=999)))


def test_o_painel_conta_o_mesmo_que_a_sessao_e_a_consulta_do_mcp_soma() -> None:
    mesa = Mesa()
    mesa.responder(*mesa.de_redes[:2])

    assert mesa.painel() == [(3, 1), (5, 5)]
    panorama = mesa.cenario.consultar_revisoes().executar()
    assert (panorama.meta_de_novos_por_dia, panorama.novos_disponiveis_hoje) == (8, 6)


def test_o_foco_de_um_espaco_nao_mexe_no_outro() -> None:
    mesa = Mesa()
    gramatica = mesa.cenario.conceito(nome="Artigos", area="Gramática")
    artigo = mesa.cenario.card_ativo(gramatica, "a ou an?")

    mesa.cenario.foco.incluir("Gramática")

    assert mesa.novos(mesa.ingles) == [artigo]
    assert mesa.novos(mesa.tecnologia) == mesa.de_redes[:3]


def test_curso_em_foco_vale_so_nos_espacos_dos_seus_conceitos() -> None:
    mesa = Mesa()
    curso = CursoId(UUID(int=900))
    outro = mesa.cenario.conceito(nome="Verbos", area="Inglês")
    verbo = mesa.cenario.card_ativo(outro, "to be?")
    mesa.cenario.cursos.definir(curso, outro)

    mesa.cenario.foco.incluir_curso(curso)

    assert mesa.novos(mesa.ingles) == [verbo]
    assert mesa.novos(mesa.tecnologia) == mesa.de_redes[:3]


def test_o_aquecimento_e_do_espaco_mas_o_aviso_atravessa() -> None:
    mesa = Mesa()
    mesa.responder(mesa.de_redes[0], nota=Nota.ERREI)
    mesa.cenario.relogio.avancar(timedelta(days=1))
    mesa.cenario.prerequisitos.ligar(mesa.conectivos, mesa.tcp)

    ingles = mesa.cenario.iniciar_sessao().executar(espaco_id=mesa.ingles)

    assert ingles.aquecimento == ()
    assert [a.nome for a in ingles.novos[0].atencao] == ["TCP"]


def test_mover_a_area_leva_a_contagem_do_dia() -> None:
    mesa = Mesa()
    mesa.responder(*mesa.de_redes[:2])

    mesa.cenario.espacos.criar("Infra", "Redes")

    assert mesa.painel() == [(3, 0), (5, 5), (5, 3)]
