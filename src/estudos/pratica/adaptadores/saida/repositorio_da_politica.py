"""Os interruptores da aprovação automática no Postgres. Não faz commit."""

from __future__ import annotations

from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.modelos import PoliticaRegistro
from estudos.pratica.dominio.politica_de_aprovacao import PoliticaDeAprovacao

_UNICA = 1


class RepositorioDaPoliticaPostgres:
    """Cumpre a porta `RepositorioDaPolitica`. A tabela tem no máximo uma linha."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self) -> PoliticaDeAprovacao:
        registro = self._sessao.get(PoliticaRegistro, _UNICA)
        if registro is None:
            return PoliticaDeAprovacao()
        return PoliticaDeAprovacao(
            ligada=registro.ligada,
            mudada_em=registro.mudada_em,
            conferencia=registro.conferencia,
        )

    def salvar(self, politica: PoliticaDeAprovacao) -> None:
        self._sessao.merge(
            PoliticaRegistro(
                id=_UNICA,
                ligada=politica.ligada,
                mudada_em=politica.mudada_em,
                conferencia=politica.conferencia,
            )
        )
        self._sessao.flush()
