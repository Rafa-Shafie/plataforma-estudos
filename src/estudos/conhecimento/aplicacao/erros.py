"""Erros dos casos de uso de Conhecimento."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.contratos.espaco import EspacoId


class ConceitoNaoEncontrado(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(f"Conceito {conceito_id} não encontrado.")
        self.conceito_id = conceito_id


class EspacoNaoEncontrado(ErroDeAplicacao):
    def __init__(self, espaco_id: EspacoId) -> None:
        super().__init__("Esse espaço não existe.")
        self.espaco_id = espaco_id


class NomeDeEspacoRepetido(ErroDeAplicacao):
    def __init__(self, nome: str) -> None:
        super().__init__(f"Já existe um espaço com o nome “{nome}”.")


class EspacoNaoPodeSair(ErroDeAplicacao):
    """Só sai um espaço vazio, e nunca o padrão (ADR 0064)."""


class OrdemDeEspacosInvalida(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("A ordem precisa ter todos os espaços, cada um uma vez.")


class AreaSemConceito(ErroDeAplicacao):
    def __init__(self, area: str) -> None:
        super().__init__("Nenhum conceito está nessa área.")
        self.area = area


class ItemDaFilaNaoEncontrado(ErroDeAplicacao):
    """Não há item da fila com esse identificador."""


class ItensDemaisNaFila(ErroDeAplicacao):
    """O pedido traz mais itens do que se aceita de uma vez."""


class CicloDePrerequisitos(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__(
            "Essa ligação faria um conceito precisar dele mesmo, direta ou indiretamente."
        )


class PrerequisitoNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esses dois conceitos não estão ligados.")


class PrerequisitosDemais(ErroDeAplicacao):
    def __init__(self, maximo: int) -> None:
        super().__init__(f"No máximo {maximo} ligações por vez.")
