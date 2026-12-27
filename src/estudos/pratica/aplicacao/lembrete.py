"""Casos de uso do lembrete de revisão (ADR 0055)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from estudos.compartilhado.relogio import Relogio
from estudos.pratica.aplicacao.erros import InscricaoNaoEncontrada, LembreteIndisponivel
from estudos.pratica.aplicacao.filas_dos_espacos import SepararPorEspaco
from estudos.pratica.aplicacao.portas import (
    EnviadorDeAvisos,
    RepositorioDeLembrete,
    ResultadoDoEnvio,
)
from estudos.pratica.dominio.lembrete import (
    APARELHOS_NO_MAXIMO,
    AVISO_DE_TESTE,
    InscricaoDeAviso,
    aviso_de_revisao,
)
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


@dataclass(frozen=True)
class EstadoDoLembrete:
    """`chave_publica` é `None` quando o servidor não está preparado para mandar avisos."""

    chave_publica: str | None
    hora: int
    aparelhos: int


class ResultadoDaRodada(StrEnum):
    ENVIADO = "enviado"
    FORA_DE_HORA = "fora_de_hora"
    """Antes da hora, ou já olhou hoje."""
    SEM_APARELHO = "sem_aparelho"
    NADA_PARA_REVISAR = "nada_para_revisar"
    FALHOU = "falhou"
    """Nenhum aparelho recebeu: a próxima rodada tenta de novo."""
    INDISPONIVEL = "indisponivel"


@dataclass(frozen=True)
class Rodada:
    resultado: ResultadoDaRodada
    aparelhos: int = 0
    cards: int = 0


class ConsultarLembrete:
    def __init__(self, *, lembretes: RepositorioDeLembrete, enviador: EnviadorDeAvisos) -> None:
        self._lembretes = lembretes
        self._enviador = enviador

    def executar(self) -> EstadoDoLembrete:
        return EstadoDoLembrete(
            chave_publica=self._enviador.chave_publica,
            hora=self._lembretes.obter().hora,
            aparelhos=len(self._lembretes.inscricoes()),
        )


class MudarHoraDoLembrete:
    def __init__(self, *, lembretes: RepositorioDeLembrete) -> None:
        self._lembretes = lembretes

    def executar(self, *, hora: int) -> None:
        self._lembretes.salvar(self._lembretes.obter().com_hora(hora))


class LigarLembrete:
    def __init__(
        self,
        *,
        lembretes: RepositorioDeLembrete,
        enviador: EnviadorDeAvisos,
        relogio: Relogio,
    ) -> None:
        self._lembretes = lembretes
        self._enviador = enviador
        self._relogio = relogio

    def executar(self, inscricao: InscricaoDeAviso) -> None:
        """Ligar de novo o mesmo aparelho não duplica. Passando do limite, sai o mais antigo."""
        if self._enviador.chave_publica is None:
            raise LembreteIndisponivel
        self._lembretes.guardar_inscricao(inscricao, em=self._relogio.agora())
        for antiga in self._lembretes.inscricoes()[:-APARELHOS_NO_MAXIMO]:
            self._lembretes.remover_inscricao(antiga.endereco)


class DesligarLembrete:
    def __init__(self, *, lembretes: RepositorioDeLembrete) -> None:
        self._lembretes = lembretes

    def executar(self, *, endereco: str) -> None:
        self._lembretes.remover_inscricao(endereco)


class MandarAvisoDeTeste:
    """Manda na hora um aviso de teste para um aparelho ligado."""

    def __init__(self, *, lembretes: RepositorioDeLembrete, enviador: EnviadorDeAvisos) -> None:
        self._lembretes = lembretes
        self._enviador = enviador

    def executar(self, *, endereco: str) -> bool:
        if self._enviador.chave_publica is None:
            raise LembreteIndisponivel
        inscricao = next((i for i in self._lembretes.inscricoes() if i.endereco == endereco), None)
        if inscricao is None:
            raise InscricaoNaoEncontrada
        resultado = self._enviador.enviar(inscricao, AVISO_DE_TESTE)
        if resultado is ResultadoDoEnvio.EXPIRADA:
            self._lembretes.remover_inscricao(endereco)
        return resultado is ResultadoDoEnvio.ENTREGUE


class EnviarLembrete:
    """Uma rodada da tarefa agendada: na hora escolhida, olha uma vez se há o que revisar."""

    def __init__(
        self,
        *,
        lembretes: RepositorioDeLembrete,
        enviador: EnviadorDeAvisos,
        filas: SepararPorEspaco,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._lembretes = lembretes
        self._enviador = enviador
        self._filas = filas
        self._relogio = relogio
        self._parametros = parametros

    def executar(self) -> Rodada:
        if self._enviador.chave_publica is None:
            return Rodada(ResultadoDaRodada.INDISPONIVEL)
        lembrete = self._lembretes.obter()
        agora = self._relogio.agora().astimezone(self._parametros.fuso)
        if not lembrete.esta_na_hora(agora):
            return Rodada(ResultadoDaRodada.FORA_DE_HORA)
        inscricoes = self._lembretes.inscricoes()
        if not inscricoes:
            return Rodada(ResultadoDaRodada.SEM_APARELHO)
        # A mesma conta da tela de revisão, somando os espaços (ADR 0064).
        quantos = sum(fila.para_revisar for fila in self._filas.executar())
        if quantos == 0:
            self._lembretes.salvar(lembrete.olhado_em(agora.date()))
            return Rodada(ResultadoDaRodada.NADA_PARA_REVISAR)

        entregues = 0
        for inscricao in inscricoes:
            resultado = self._enviador.enviar(inscricao, aviso_de_revisao(quantos))
            if resultado is ResultadoDoEnvio.ENTREGUE:
                entregues += 1
            elif resultado is ResultadoDoEnvio.EXPIRADA:
                self._lembretes.remover_inscricao(inscricao.endereco)
        if entregues == 0:
            return Rodada(ResultadoDaRodada.FALHOU, cards=quantos)
        self._lembretes.salvar(lembrete.olhado_em(agora.date()))
        return Rodada(ResultadoDaRodada.ENVIADO, aparelhos=entregues, cards=quantos)
