"""Erros dos casos de uso do Currículo."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao


class CursoNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esse curso não existe.")


class ModuloNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esse módulo não existe neste curso.")


class CursoRepetido(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Já existe um curso com esse nome.")
