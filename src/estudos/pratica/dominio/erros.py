"""Regras violadas no domínio de Prática."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeDominio


class ConteudoDeCardInvalido(ErroDeDominio):
    """A frente ou o verso do card está vazio."""


class TransicaoDeCardInvalida(ErroDeDominio):
    """A situação atual do card não permite a mudança pedida."""


class CardNaoEstaAtivo(ErroDeDominio):
    """Só um card aprovado (ativo) pode ser respondido."""


class RespostaNaoPodeSerDesfeita(ErroDeDominio):
    """A revisão já foi anulada, é de antes do desfazer ou o card não está mais na revisão."""


class DuvidaInvalida(ErroDeDominio):
    """A pergunta está vazia ou algum texto passa do tamanho."""


class DadoPessoalNaDuvida(ErroDeDominio):
    """O diário de dúvidas não guarda e-mail nem número longo."""


class ParametrosDeRevisaoInvalidos(ErroDeDominio):
    """Os parâmetros de revisão não fazem sentido."""


class MetaDeNovosInvalida(ErroDeDominio):
    """A meta de cards novos de um espaço está fora do intervalo."""


class ParecerInvalido(ErroDeDominio):
    """O parecer da conferência está incompleto."""


class TentativaInvalida(ErroDeDominio):
    pass


class DadoPessoalNaTentativa(ErroDeDominio):
    pass


class InscricaoInvalida(ErroDeDominio):
    """O aparelho não entregou um endereço de aviso e chaves válidos."""


class HoraDoLembreteInvalida(ErroDeDominio):
    """A hora do lembrete vai de 0 a 23."""
