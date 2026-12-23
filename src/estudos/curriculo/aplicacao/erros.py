"""Erros dos casos de uso do Currículo."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao


class CursoNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esse curso não existe.")


class ModuloNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esse módulo não existe neste curso.")


class MaterialNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esse material não existe neste módulo.")


class CursoGrandeDemais(ErroDeAplicacao):
    def __init__(self, maximo_de_modulos: int, maximo_de_materiais: int) -> None:
        super().__init__(
            f"Registre no máximo {maximo_de_modulos} módulos por vez, com até "
            f"{maximo_de_materiais} materiais cada."
        )


class ConceitoIndisponivel(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Um dos conceitos não existe ou foi descartado.")


class CursoRepetido(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Já existe um curso com esse nome.")
