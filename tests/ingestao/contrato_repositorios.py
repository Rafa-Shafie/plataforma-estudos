"""Contrato do repositório de despejos: o fake e o Postgres precisam se comportar igual."""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from estudos.ingestao.contratos.despejo import DespejoId
from estudos.ingestao.dominio.despejo import Despejo
from estudos.pratica.contratos.card import CardId

DIA = date(2026, 12, 7)
AGORA = datetime(2026, 12, 7, 15, 0, tzinfo=UTC)


def _despejo(
    numero: int = 1, *, texto: str = "AVL gira para balancear.", dia: date = DIA
) -> Despejo:
    return Despejo(
        id=DespejoId(UUID(int=numero)),
        texto=texto,
        dia_de_estudo=dia,
        registrado_em=AGORA,
        conceito_ids=(ConceitoId(UUID(int=12)), ConceitoId(UUID(int=11))),
        card_ids=(CardId(UUID(int=21)),),
    )


class ContratoDoRepositorioDeDespejos:
    def test_guarda_e_acha_pelo_dia_e_pelo_texto(self, despejos: RepositorioDeDespejos) -> None:
        despejo = _despejo()
        despejos.salvar(despejo)

        achado = despejos.obter_do_dia(dia_de_estudo=DIA, impressao=despejo.impressao)

        assert achado is not None
        assert (achado.id, achado.texto, achado.dia_de_estudo, achado.registrado_em) == (
            despejo.id,
            despejo.texto,
            DIA,
            AGORA,
        )
        assert sorted(achado.conceito_ids) == sorted(despejo.conceito_ids)
        assert achado.card_ids == despejo.card_ids

    def test_outro_dia_ou_outro_texto_nao_acha(self, despejos: RepositorioDeDespejos) -> None:
        despejo = _despejo()
        despejos.salvar(despejo)

        outro_texto = _despejo(2, texto="Heap é uma árvore.").impressao

        assert (
            despejos.obter_do_dia(dia_de_estudo=date(2026, 12, 8), impressao=despejo.impressao)
            is None
        )
        assert despejos.obter_do_dia(dia_de_estudo=DIA, impressao=outro_texto) is None

    def test_despejo_sem_propostas_volta_sem_propostas(
        self, despejos: RepositorioDeDespejos
    ) -> None:
        vazio = Despejo(
            id=DespejoId(UUID(int=3)),
            texto="Não lembrei de nada.",
            dia_de_estudo=DIA,
            registrado_em=AGORA,
        )
        despejos.salvar(vazio)

        achado = despejos.obter_do_dia(dia_de_estudo=DIA, impressao=vazio.impressao)

        assert achado is not None
        assert (achado.conceito_ids, achado.card_ids) == ((), ())
