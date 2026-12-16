"""O lembrete no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.modelos import InscricaoDeAvisoRegistro, LembreteRegistro
from estudos.pratica.dominio.lembrete import InscricaoDeAviso, Lembrete

# Número do cadeado do Postgres que protege o lembrete (os outros são 001 a 005): duas rodadas
# ao mesmo tempo não mandam o aviso duas vezes.
_CADEADO_DO_LEMBRETE = 7_242_006
_LINHA_UNICA = 1


class RepositorioDeLembretePostgres:
    """Cumpre a porta `RepositorioDeLembrete`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self) -> Lembrete:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DO_LEMBRETE)))
        registro = self._sessao.get(LembreteRegistro, _LINHA_UNICA)
        if registro is None:
            return Lembrete()
        return Lembrete(hora=registro.hora, ultimo_dia=registro.ultimo_dia)

    def salvar(self, lembrete: Lembrete) -> None:
        self._sessao.merge(
            LembreteRegistro(id=_LINHA_UNICA, hora=lembrete.hora, ultimo_dia=lembrete.ultimo_dia)
        )
        self._sessao.flush()

    def inscricoes(self) -> Sequence[InscricaoDeAviso]:
        """Da mais antiga para a mais nova."""
        registros = self._sessao.scalars(
            select(InscricaoDeAvisoRegistro).order_by(
                InscricaoDeAvisoRegistro.ligada_em, InscricaoDeAvisoRegistro.endereco
            )
        )
        return tuple(
            InscricaoDeAviso(endereco=r.endereco, chave_publica=r.chave_publica, segredo=r.segredo)
            for r in registros
        )

    def guardar_inscricao(self, inscricao: InscricaoDeAviso, *, em: datetime) -> None:
        self._sessao.merge(
            InscricaoDeAvisoRegistro(
                endereco=inscricao.endereco,
                chave_publica=inscricao.chave_publica,
                segredo=inscricao.segredo,
                ligada_em=em,
            )
        )
        self._sessao.flush()

    def remover_inscricao(self, endereco: str) -> None:
        self._sessao.execute(
            delete(InscricaoDeAvisoRegistro).where(InscricaoDeAvisoRegistro.endereco == endereco)
        )
        self._sessao.flush()
