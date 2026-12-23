"""Regras do Currículo que podem ser violadas."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeDominio


class CursoInvalido(ErroDeDominio):
    """Um texto do curso ou do módulo está vazio ou passa do tamanho."""


class DadoPessoalNoCurso(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("Curso e módulo não guardam e-mail nem número longo.")


class EnderecoInvalido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__(
            "O endereço do material precisa começar com http:// ou https://, sem usuário nem "
            "e-mail, e ter até 500 caracteres."
        )


class MaterialRepetido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("Este módulo já tem um material com esse título.")


class ModuloRemovido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("O módulo foi removido. Restaure antes de mexer nele.")


class CursoSoAcompanha(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("Este curso é só para acompanhar: não se liga a conceitos.")


class ModuloRepetido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("Este curso já tem um módulo com esse nome.")


class CursoRemovido(ErroDeDominio):
    def __init__(self) -> None:
        super().__init__("O curso foi removido. Restaure antes de mexer nele.")
