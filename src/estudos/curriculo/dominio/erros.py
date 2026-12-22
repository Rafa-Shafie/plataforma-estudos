"""Regras do Currículo que podem ser violadas."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeDominio


class CursoInvalido(ErroDeDominio):
    """Um texto do curso ou do módulo está vazio ou passa do tamanho."""


class DadoPessoalNoCurso(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("Curso e módulo não guardam e-mail nem número longo.")


class ModuloRepetido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("Este curso já tem um módulo com esse nome.")


class CursoRemovido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("O curso foi removido. Restaure antes de mexer nele.")
