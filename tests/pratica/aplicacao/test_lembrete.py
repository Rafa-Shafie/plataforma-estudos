"""O lembrete sai na hora escolhida, uma vez por dia e só se houver card (ADR 0055)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from estudos.pratica.aplicacao.erros import InscricaoNaoEncontrada, LembreteIndisponivel
from estudos.pratica.aplicacao.lembrete import (
    ConsultarLembrete,
    EnviarLembrete,
    LigarLembrete,
    MandarAvisoDeTeste,
    MudarHoraDoLembrete,
    ResultadoDaRodada,
)
from estudos.pratica.aplicacao.portas import ResultadoDoEnvio
from estudos.pratica.dominio.lembrete import AVISO_DE_TESTE
from tests.pratica.aplicacao.cenario import MEIO_DIA, Cenario
from tests.pratica.aplicacao.fakes import EnviadorDeTeste, RepositorioDeLembreteEmMemoria
from tests.pratica.contrato_do_lembrete import inscricao

VINTE_HORAS = MEIO_DIA.replace(hour=20)
ENDERECO = inscricao().endereco


class Mesa:
    """O lembrete já ligado num aparelho, com um card esperando."""

    def __init__(self, *, agora: datetime = VINTE_HORAS, ligado: bool = True) -> None:
        self.cenario = Cenario(inicio=agora)
        self.lembretes = RepositorioDeLembreteEmMemoria()
        self.enviador = EnviadorDeTeste()
        if ligado:
            self.ligar().executar(inscricao())

    def ligar(self) -> LigarLembrete:
        return LigarLembrete(
            lembretes=self.lembretes, enviador=self.enviador, relogio=self.cenario.relogio
        )

    def enviar(self) -> ResultadoDaRodada:
        return (
            EnviarLembrete(
                lembretes=self.lembretes,
                enviador=self.enviador,
                filas=self.cenario.filas(),
                relogio=self.cenario.relogio,
                parametros=self.cenario.parametros,
            )
            .executar()
            .resultado
        )

    def card(self) -> None:
        self.cenario.card_ativo(self.cenario.conceito())

    def passar(self, **quanto: int) -> None:
        self.cenario.relogio.avancar(timedelta(**quanto))


def test_na_hora_manda_a_quantidade_de_cards_da_sessao() -> None:
    mesa = Mesa()
    mesa.card()
    mesa.card()

    assert mesa.enviar() is ResultadoDaRodada.ENVIADO
    [(endereco, aviso)] = mesa.enviador.enviados
    assert (endereco, aviso.corpo) == (ENDERECO, "2 cards para revisar")


def test_soma_o_que_ha_em_todos_os_espacos() -> None:
    mesa = Mesa()
    mesa.cenario.espacos.criar("Inglês", "Inglês")
    mesa.card()
    mesa.cenario.card_ativo(mesa.cenario.conceito(area="Inglês"))

    mesa.enviar()

    assert mesa.enviador.enviados[0][1].corpo == "2 cards para revisar"


def test_antes_da_hora_nao_manda() -> None:
    mesa = Mesa(agora=MEIO_DIA.replace(hour=19, minute=59))
    mesa.card()

    assert mesa.enviar() is ResultadoDaRodada.FORA_DE_HORA
    assert mesa.enviador.enviados == []


def test_a_hora_e_a_do_fuso_dele_e_nao_a_do_relogio_do_servidor() -> None:
    # 22h59 em UTC: para o relógio do servidor já passou das 20h; em São Paulo são 19h59.
    mesa = Mesa(agora=MEIO_DIA.replace(hour=19, minute=59).astimezone(UTC))
    mesa.card()

    assert mesa.enviar() is ResultadoDaRodada.FORA_DE_HORA
    mesa.passar(minutes=1)
    assert mesa.enviar() is ResultadoDaRodada.ENVIADO


def test_no_maximo_um_por_dia() -> None:
    mesa = Mesa()
    mesa.card()
    mesa.enviar()
    mesa.passar(hours=1)

    assert mesa.enviar() is ResultadoDaRodada.FORA_DE_HORA
    mesa.passar(hours=23)
    assert mesa.enviar() is ResultadoDaRodada.ENVIADO
    assert len(mesa.enviador.enviados) == 2


def test_sem_card_nao_manda_e_nao_olha_de_novo_no_mesmo_dia() -> None:
    mesa = Mesa()

    assert mesa.enviar() is ResultadoDaRodada.NADA_PARA_REVISAR
    mesa.card()
    mesa.passar(hours=1)
    assert mesa.enviar() is ResultadoDaRodada.FORA_DE_HORA
    assert mesa.enviador.enviados == []


def test_se_nenhum_aparelho_recebe_tenta_de_novo_na_hora_seguinte() -> None:
    mesa = Mesa()
    mesa.card()
    mesa.enviador.respostas[ENDERECO] = ResultadoDoEnvio.FALHOU

    assert mesa.enviar() is ResultadoDaRodada.FALHOU

    mesa.enviador.respostas.clear()
    mesa.passar(hours=1)
    assert mesa.enviar() is ResultadoDaRodada.ENVIADO


def test_aparelho_que_deixou_de_existir_sai_da_lista() -> None:
    mesa = Mesa()
    mesa.card()
    mesa.enviador.respostas[ENDERECO] = ResultadoDoEnvio.EXPIRADA

    assert mesa.enviar() is ResultadoDaRodada.FALHOU
    assert mesa.lembretes.inscricoes() == ()
    assert mesa.enviar() is ResultadoDaRodada.SEM_APARELHO


def test_mudar_a_hora_vale_na_proxima_rodada() -> None:
    mesa = Mesa(agora=MEIO_DIA)
    mesa.card()
    MudarHoraDoLembrete(lembretes=mesa.lembretes).executar(hora=12)

    assert mesa.enviar() is ResultadoDaRodada.ENVIADO


def test_o_sexto_aparelho_tira_o_mais_antigo() -> None:
    mesa = Mesa(ligado=False)
    for numero in range(6):
        mesa.ligar().executar(inscricao(f"aparelho-{numero}"))
        mesa.passar(minutes=1)

    ligados = [i.endereco.rsplit("/", 1)[1] for i in mesa.lembretes.inscricoes()]
    assert ligados == [f"aparelho-{n}" for n in range(1, 6)]


def test_o_teste_manda_na_hora_sem_contar_como_o_do_dia() -> None:
    mesa = Mesa()
    mesa.card()

    testar = MandarAvisoDeTeste(lembretes=mesa.lembretes, enviador=mesa.enviador)
    assert testar.executar(endereco=ENDERECO)
    assert mesa.enviador.enviados == [(ENDERECO, AVISO_DE_TESTE)]
    assert mesa.enviar() is ResultadoDaRodada.ENVIADO

    with pytest.raises(InscricaoNaoEncontrada):
        testar.executar(endereco="https://web.push.apple.com/outro")


def test_servidor_sem_chave_nao_liga_nem_envia() -> None:
    mesa = Mesa(ligado=False)
    mesa.enviador.chave_publica = None

    with pytest.raises(LembreteIndisponivel):
        mesa.ligar().executar(inscricao())
    assert mesa.enviar() is ResultadoDaRodada.INDISPONIVEL
    estado = ConsultarLembrete(lembretes=mesa.lembretes, enviador=mesa.enviador).executar()
    assert (estado.chave_publica, estado.hora, estado.aparelhos) == (None, 20, 0)
