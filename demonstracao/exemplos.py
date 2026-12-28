"""Os dados inventados da demonstração (ADR 0067), criados pelos casos de uso do app.

Todo texto aqui foi escrito para a demonstração: nada vem do banco de ninguém. O relógio anda
para trás para haver histórico, e volta para agora no fim.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timedelta

from estudos.conhecimento.aplicacao.fila_de_aprendizado import PedidoDeAprendizado
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.fila_de_aprendizado import Prioridade, TipoDeOrigem
from estudos.curriculo.aplicacao.registrar_curso import PedidoDeModulo
from estudos.curriculo.dominio.curso import (
    DadosDoCurso,
    DadosDoMaterial,
    OrigemDoCurso,
    TipoDeMaterial,
)
from estudos.plataforma.composicao import CasosDeUso
from estudos.pratica.aplicacao.duvidas import PedidoDeDuvida
from estudos.pratica.aplicacao.tentativas import PedidoDeTentativa
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.contratos.tentativa import Fonte, TipoDeErro
from estudos.pratica.dominio.duvida import OrigemDaDuvida

ESPACO_DE_IDIOMA = "Inglês"
DIAS_DE_HISTORICO = 21


@dataclass
class RelogioAjustavel:
    """Um relógio que a demonstração põe no dia que quiser."""

    instante: datetime

    def agora(self) -> datetime:
        return self.instante


Transacao = Callable[[], AbstractContextManager[CasosDeUso]]


@dataclass(frozen=True)
class Exemplo:
    conceito: str
    area: str
    nivel: NivelDoConceito
    cards: tuple[CardProposto, ...]


def _pergunta(frente: str, verso: str) -> CardProposto:
    return CardProposto(frente=frente, verso=verso)


def _escolha(frente: str, verso: str, alternativas: Sequence[str], correta: int) -> CardProposto:
    return CardProposto(
        frente=frente,
        verso=verso,
        tipo="multipla_escolha",
        detalhes={"alternativas": list(alternativas), "correta": correta},
    )


def _termo(frente: str, verso: str, como_funciona: str, onde_aparece: str) -> CardProposto:
    return CardProposto(
        frente=frente,
        verso=verso,
        tipo="termo",
        detalhes={"como_funciona": como_funciona, "onde_aparece": onde_aparece},
    )


BASICO = NivelDoConceito.BASICO
MEIO = NivelDoConceito.INTERMEDIARIO

APROVADOS = (
    Exemplo(
        "DNS",
        "Redes",
        BASICO,
        (
            _pergunta(
                "Para que serve o DNS?",
                "Traduz um nome, como exemplo.com, no endereço IP do servidor.",
            ),
            _termo(
                "TTL",
                "Por quanto tempo uma resposta de DNS pode ficar guardada em cache.",
                "Cada registro traz um número de segundos; vencido, o resolvedor pergunta de novo.",
                "Na troca do servidor de um site: com TTL baixo, a mudança vale mais depressa.",
            ),
        ),
    ),
    Exemplo(
        "HTTP",
        "Redes",
        BASICO,
        (
            _escolha(
                "Qual código HTTP diz que o recurso não foi encontrado?",
                "404: o servidor foi alcançado, mas não há nada naquele endereço.",
                ("200", "301", "404", "500"),
                2,
            ),
            _pergunta(
                "Qual é a diferença entre GET e POST?",
                "GET pede um recurso e não deve mudar nada no servidor. POST envia dados para "
                "o servidor processar, e repetir pode criar duas vezes.",
            ),
        ),
    ),
    Exemplo(
        "HTTPS e TLS",
        "Redes",
        MEIO,
        (
            _pergunta(
                "O que o HTTPS garante que o HTTP não garante?",
                "Sigilo e integridade no caminho, e que o servidor é quem o certificado diz.",
            ),
        ),
    ),
    Exemplo(
        "Commit",
        "Git",
        BASICO,
        (
            _pergunta(
                "O que um commit guarda?",
                "Uma foto dos arquivos versionados, o autor, a data, a mensagem e o commit "
                "anterior.",
            ),
            _escolha(
                "Qual comando põe uma mudança na área de preparação?",
                "`git add` prepara; `git commit` grava o que foi preparado.",
                ("git add", "git commit", "git push", "git pull"),
                0,
            ),
        ),
    ),
    Exemplo(
        "Branch",
        "Git",
        BASICO,
        (
            _termo(
                "Branch",
                "Um ponteiro móvel para um commit.",
                "A cada commit novo, o ponteiro da branch atual avança.",
                "Para trabalhar numa mudança sem mexer na versão principal.",
            ),
        ),
    ),
    Exemplo(
        "Merge e rebase",
        "Git",
        MEIO,
        (
            _pergunta(
                "Qual é a diferença entre merge e rebase?",
                "Merge junta as duas histórias com um commit de junção. Rebase reaplica os seus "
                "commits em cima da outra branch, reescrevendo a história.",
            ),
        ),
    ),
    Exemplo(
        "SELECT e WHERE",
        "Banco de dados",
        BASICO,
        (
            _pergunta(
                "Em que ordem o banco aplica WHERE e GROUP BY?",
                "Primeiro o WHERE filtra as linhas, depois o GROUP BY agrupa. Para filtrar os "
                "grupos existe o HAVING.",
            ),
        ),
    ),
    Exemplo(
        "JOIN",
        "Banco de dados",
        MEIO,
        (
            _escolha(
                "Qual JOIN mantém todas as linhas da tabela da esquerda?",
                "O LEFT JOIN; sem par na direita, as colunas de lá vêm vazias.",
                ("INNER JOIN", "LEFT JOIN", "CROSS JOIN"),
                1,
            ),
            _pergunta("O que o INNER JOIN devolve?", "Só as linhas que têm par nas duas tabelas."),
        ),
    ),
    Exemplo(
        "Índice",
        "Banco de dados",
        MEIO,
        (
            _termo(
                "Índice",
                "Uma estrutura à parte que leva do valor de uma coluna às linhas.",
                "Em geral é uma árvore ordenada: o banco desce por ela em vez de ler a tabela "
                "inteira.",
                "Em colunas usadas no WHERE e no JOIN. Custa espaço e deixa a escrita mais lenta.",
            ),
        ),
    ),
    Exemplo(
        "Falsos cognatos",
        ESPACO_DE_IDIOMA,
        BASICO,
        (
            _escolha(
                "O que significa 'actually'?",
                "'Na verdade'. 'Atualmente' é 'currently'.",
                ("atualmente", "na verdade", "ativamente"),
                1,
            ),
            _pergunta("O que significa 'pretend'?", "Fingir. 'Pretender' é 'intend'."),
        ),
    ),
    Exemplo(
        "Phrasal verbs do dia a dia",
        ESPACO_DE_IDIOMA,
        BASICO,
        (
            _pergunta("O que significa 'look up'?", "Procurar uma informação."),
            _pergunta("O que significa 'give up'?", "Desistir."),
        ),
    ),
)

# Ficam na aba Aprovar, para quem testa aprovar ou descartar.
PROPOSTOS = (
    Exemplo(
        "Cache HTTP",
        "Redes",
        MEIO,
        (
            _pergunta(
                "Para que serve o cabeçalho Cache-Control?",
                "Diz quem pode guardar a resposta e por quanto tempo.",
            ),
        ),
    ),
    Exemplo(
        "Stash",
        "Git",
        BASICO,
        (
            _pergunta(
                "Para que serve o `git stash`?",
                "Guarda as mudanças ainda sem commit e deixa a pasta limpa, para retomar depois.",
            ),
        ),
    ),
)

PREREQUISITOS = (
    ("HTTPS e TLS", "HTTP"),
    ("HTTP", "DNS"),
    ("Merge e rebase", "Branch"),
    ("Branch", "Commit"),
    ("JOIN", "SELECT e WHERE"),
    ("Índice", "SELECT e WHERE"),
)

# (dias atrás, conceito, posição do card, nota, confiança marcada antes de revelar)
HISTORICO = (
    (20, "DNS", 0, Nota.BOM, Confianca.SEGURO),
    (20, "DNS", 1, Nota.DIFICIL, Confianca.TALVEZ),
    (20, "HTTP", 0, Nota.ERREI, Confianca.CERTEZA),
    (20, "HTTP", 1, Nota.BOM, Confianca.SEGURO),
    (17, "Commit", 0, Nota.BOM, Confianca.SEGURO),
    (17, "Commit", 1, Nota.FACIL, Confianca.CERTEZA),
    (17, "Falsos cognatos", 0, Nota.BOM, Confianca.TALVEZ),
    (17, "Falsos cognatos", 1, Nota.ERREI, Confianca.SEGURO),
    (14, "HTTP", 0, Nota.BOM, Confianca.TALVEZ),
    (14, "DNS", 1, Nota.BOM, Confianca.SEGURO),
    (14, "Branch", 0, Nota.BOM, Confianca.CHUTANDO),
    (14, "SELECT e WHERE", 0, Nota.ERREI, Confianca.CERTEZA),
    (9, "DNS", 0, Nota.BOM, Confianca.CERTEZA),
    (9, "SELECT e WHERE", 0, Nota.DIFICIL, Confianca.TALVEZ),
    (9, "Falsos cognatos", 1, Nota.BOM, Confianca.SEGURO),
    (5, "HTTP", 0, Nota.BOM, Confianca.CERTEZA),
    (5, "Commit", 0, Nota.BOM, Confianca.CERTEZA),
    (5, "Branch", 0, Nota.BOM, Confianca.SEGURO),
    (2, "SELECT e WHERE", 0, Nota.ERREI, Confianca.SEGURO),
    (2, "HTTP", 1, Nota.DIFICIL, Confianca.TALVEZ),
)


def semear(transacao: Transacao, relogio: RelogioAjustavel) -> bool:
    """Cria os exemplos numa transação só. Num banco que já tem dados, não escreve e diz não."""
    agora = relogio.agora()
    try:
        with transacao() as casos:
            if _ja_tem_dados(casos):
                return False
            relogio.instante = agora - timedelta(days=DIAS_DE_HISTORICO)
            casos.criar_espaco().executar(nome=ESPACO_DE_IDIOMA)
            conceitos, cards = _criar_conceitos(casos)
            _criar_historico(casos, relogio, agora, cards)
            relogio.instante = agora
            _criar_o_resto(casos, conceitos)
            return True
    finally:
        relogio.instante = agora


def _ja_tem_dados(casos: CasosDeUso) -> bool:
    conceitos = any(casos.listar_conceitos().executar(situacao=s) for s in SituacaoDeAprovacao)
    return (
        conceitos
        or bool(casos.listar_cursos().executar())
        or bool(casos.consultar_fila().executar().itens)
        or bool(casos.consultar_duvidas().executar().abertas)
    )


def _criar_conceitos(
    casos: CasosDeUso,
) -> tuple[dict[str, ConceitoId], dict[str, tuple[CardId, ...]]]:
    conceitos: dict[str, ConceitoId] = {}
    cards: dict[str, tuple[CardId, ...]] = {}
    for exemplo in APROVADOS + PROPOSTOS:
        criado = casos.propor_conceito_com_cards().executar(
            nome=exemplo.conceito,
            area=exemplo.area,
            nivel=exemplo.nivel,
            cards=exemplo.cards,
            origem=OrigemDoCard.MANUAL,
        )
        conceitos[exemplo.conceito] = criado.conceito_id
        cards[exemplo.conceito] = criado.card_ids
    for exemplo in APROVADOS:
        casos.aprovar_conceito_com_cards().executar(conceito_id=conceitos[exemplo.conceito])
    for conceito, prerequisito in PREREQUISITOS:
        casos.ligar_prerequisito().executar(
            conceito_id=conceitos[conceito], prerequisito_id=conceitos[prerequisito]
        )
    return conceitos, cards


def _criar_historico(
    casos: CasosDeUso,
    relogio: RelogioAjustavel,
    agora: datetime,
    cards: dict[str, tuple[CardId, ...]],
) -> None:
    for ordem, (dias, conceito, posicao, nota, confianca) in enumerate(HISTORICO):
        # Alguns segundos entre uma resposta e outra, como numa revisão de verdade.
        relogio.instante = agora - timedelta(days=dias) + timedelta(seconds=20 * ordem)
        casos.responder_card().executar(
            card_id=cards[conceito][posicao], nota=nota, confianca=confianca
        )


def _criar_o_resto(casos: CasosDeUso, conceitos: dict[str, ConceitoId]) -> None:
    """Curso, fila de aprendizado, dúvida e caderno de erros."""
    curso = casos.registrar_curso().executar(
        DadosDoCurso(
            nome="Fundamentos da Web (exemplo)",
            origem=OrigemDoCurso.AUTORAL,
            nivel_alvo=NivelDoConceito.INTERMEDIARIO,
        ),
        (
            PedidoDeModulo(
                "Redes",
                materiais=(
                    DadosDoMaterial(
                        "MDN: visão geral do HTTP",
                        TipoDeMaterial.ARTIGO,
                        "https://developer.mozilla.org/pt-BR/docs/Web/HTTP/Overview",
                    ),
                ),
            ),
            PedidoDeModulo("Banco de dados"),
        ),
    )
    nomes_por_modulo = {
        "Redes": ("DNS", "HTTP", "HTTPS e TLS"),
        "Banco de dados": ("SELECT e WHERE", "JOIN", "Índice"),
    }
    for modulo in curso.curso.modulos:
        casos.ligar_conceitos().executar(
            curso_id=curso.curso.id,
            modulo_id=modulo.id,
            conceito_ids=[conceitos[nome] for nome in nomes_por_modulo[modulo.nome]],
        )

    casos.registrar_na_fila().executar(
        (
            PedidoDeAprendizado(
                nome="Contêineres",
                area="Infraestrutura",
                prioridade=Prioridade.ALTA,
                origem_tipo=TipoDeOrigem.PROJETO,
                contexto="Apareceu ao empacotar um app de exemplo.",
            ),
            PedidoDeAprendizado(
                nome="WebSocket",
                area="Redes",
                prioridade=Prioridade.MEDIA,
                origem_tipo=TipoDeOrigem.CURSO,
                contexto="Citado numa aula sobre atualização em tempo real.",
            ),
        )
    )
    casos.registrar_duvidas().executar(
        (
            PedidoDeDuvida(
                pergunta="Por que um índice deixa a escrita mais lenta?",
                origem_tipo=OrigemDaDuvida.CURSO,
                conceito_id=conceitos["Índice"],
            ),
        )
    )
    registradas = casos.registrar_tentativas().executar(
        tuple(
            PedidoDeTentativa(
                fonte=Fonte.LISTA,
                atividade="Lista 1 (exemplo)",
                questao=numero,
                conceito_id=conceitos[nome],
                acertou=False,
                tipo_de_erro=TipoDeErro.APLICACAO,
            )
            for numero, nome in enumerate(("JOIN", "Índice", "SELECT e WHERE"), start=1)
        )
    )
    casos.confirmar_tentativas().executar([r.tentativa.tentativa_id for r in registradas])
    # Esta fica por confirmar, para quem testa decidir.
    casos.registrar_tentativas().executar(
        (
            PedidoDeTentativa(
                fonte=Fonte.SIMULADO,
                atividade="Simulado 1 (exemplo)",
                questao=4,
                conceito_id=conceitos["HTTP"],
                acertou=False,
                tipo_de_erro=TipoDeErro.LACUNA,
            ),
        )
    )
