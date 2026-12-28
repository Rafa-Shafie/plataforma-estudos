"""Raiz de composição: liga os casos de uso dos contextos às portas reais (ADR 0003 e ADR 0023).

É o único lugar que conhece todos os contextos ao mesmo tempo. A rota REST e a ferramenta MCP
pedem uma transação, recebem os casos de uso prontos e usam só eles.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from estudos.avaliacao.adaptadores.saida.repositorio_de_respostas import (
    RepositorioDeRespostasPostgres,
)
from estudos.avaliacao.adaptadores.saida.repositorio_de_resultados import (
    RepositorioDeResultadosPostgres,
)
from estudos.avaliacao.aplicacao.consultar_erros import ConsultarErros
from estudos.avaliacao.aplicacao.consultar_evidencia import ConsultarEvidencia
from estudos.avaliacao.aplicacao.consultar_progresso import ConsultarProgresso
from estudos.avaliacao.aplicacao.consultar_retrospectiva import ConsultarRetrospectiva
from estudos.avaliacao.aplicacao.portas import (
    RepositorioDeRespostas,
    RepositorioDeResultados,
    RevisoesPublicadas,
    TentativasPublicadas,
)
from estudos.compartilhado.evento import PublicadorDeEventos
from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.adaptadores.saida.repositorio_da_fila import RepositorioDaFilaPostgres
from estudos.conhecimento.adaptadores.saida.repositorio_de_conceitos import (
    RepositorioDeConceitosPostgres,
)
from estudos.conhecimento.adaptadores.saida.repositorio_de_espacos import (
    RepositorioDeEspacosPostgres,
)
from estudos.conhecimento.adaptadores.saida.repositorio_de_prerequisitos import (
    RepositorioDePrerequisitosPostgres,
)
from estudos.conhecimento.aplicacao.comandos_de_conceitos import (
    ComandosDeConceitosPelosCasosDeUso,
)
from estudos.conhecimento.aplicacao.consulta_de_conceitos import ConsultaDeConceitosPeloRepositorio
from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import AprovarConceito
from estudos.conhecimento.aplicacao.editar_conceito import EditarConceito
from estudos.conhecimento.aplicacao.espacos import (
    ConsultaDeEspacosPeloRepositorio,
    CriarEspaco,
    ListarEspacos,
    MoverArea,
    OrdenarEspacos,
    RenomearEspaco,
    TirarEspaco,
)
from estudos.conhecimento.aplicacao.fila_de_aprendizado import (
    ConsultarFila,
    DescartarItemDaFila,
    MudarItemDaFila,
    RegistrarNaFila,
    RestaurarItemDaFila,
)
from estudos.conhecimento.aplicacao.listar_conceitos import ListarConceitos
from estudos.conhecimento.aplicacao.portas import (
    RepositorioDaFila,
    RepositorioDeConceitos,
    RepositorioDeEspacos,
    RepositorioDePrerequisitos,
)
from estudos.conhecimento.aplicacao.prerequisitos import (
    ConsultarPrerequisitos,
    LigarPrerequisito,
    LigarPrerequisitosDoAssistente,
    TirarPrerequisito,
)
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.curriculo.adaptadores.saida.repositorio_de_cursos import RepositorioDeCursosPostgres
from estudos.curriculo.aplicacao.consultas import ConsultaDeCursosPeloRepositorio
from estudos.curriculo.aplicacao.cursos import (
    AdicionarMaterial,
    AdicionarModulo,
    CriarCurso,
    EditarCurso,
    EditarMaterial,
    LigarConceitos,
    ListarCursos,
    RemoverCurso,
    RemoverMaterial,
    RemoverModulo,
    RenomearModulo,
    RestaurarCurso,
    RestaurarMaterial,
    RestaurarModulo,
)
from estudos.curriculo.aplicacao.portas import RepositorioDeCursos
from estudos.curriculo.aplicacao.registrar_curso import RegistrarCurso
from estudos.ingestao.adaptadores.saida.repositorio_de_despejos import (
    RepositorioDeDespejosPostgres,
)
from estudos.ingestao.aplicacao.listar_despejos import ListarDespejos
from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from estudos.ingestao.aplicacao.registrar_despejo import RegistrarDespejo
from estudos.ingestao.aplicacao.textos_dos_cards import TextosDosCards
from estudos.plataforma.configuracao import Configuracao
from estudos.plataforma.persistencia.outbox import PublicadorNoOutbox
from estudos.plataforma.persistencia.revisoes_publicadas import RevisoesPublicadasNoOutbox
from estudos.plataforma.persistencia.sessao import criar_engine, criar_fabrica_de_sessoes
from estudos.plataforma.persistencia.tentativas_publicadas import TentativasPublicadasNoOutbox
from estudos.plataforma.relogio_e_ids import GeradorDeIdsAleatorios, RelogioDoSistema
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.adaptadores.saida.repositorio_da_politica import (
    RepositorioDaPoliticaPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_de_cards import RepositorioDeCardsPostgres
from estudos.pratica.adaptadores.saida.repositorio_de_duvidas import RepositorioDeDuvidasPostgres
from estudos.pratica.adaptadores.saida.repositorio_de_lembrete import RepositorioDeLembretePostgres
from estudos.pratica.adaptadores.saida.repositorio_de_metas import RepositorioDeMetasPostgres
from estudos.pratica.adaptadores.saida.repositorio_de_revisoes import (
    RepositorioDeRevisoesPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_de_tentativas import (
    RepositorioDeTentativasPostgres,
)
from estudos.pratica.adaptadores.saida.repositorio_do_foco import RepositorioDoFocoPostgres
from estudos.pratica.adaptadores.saida.web_push import EnviadorWebPush, SemEnvio
from estudos.pratica.aplicacao.aprovacao_automatica import (
    AplicarPolitica,
    AprovarTudoDaFila,
    ConsultarAutomacao,
    DesfazerLote,
    MudarAprovacaoAutomatica,
)
from estudos.pratica.aplicacao.arquivo import ArquivarAreas, ConsultarArquivo, TrazerDeVolta
from estudos.pratica.aplicacao.comandos_de_cards import ComandosDeCardsPelosCasosDeUso
from estudos.pratica.aplicacao.conferencia import DarParecer, ListarParaConferir
from estudos.pratica.aplicacao.consulta_de_cards import ConsultaDeCardsPeloRepositorio
from estudos.pratica.aplicacao.consultar_conceitos import ConsultarConceitos
from estudos.pratica.aplicacao.consultar_historico import ConsultarHistorico
from estudos.pratica.aplicacao.consultar_revisoes import ConsultarRevisoes
from estudos.pratica.aplicacao.contar_cards_por_conceito import ContarCardsPorConceito
from estudos.pratica.aplicacao.contar_revisoes_por_dia import ContarRevisoesPorDia
from estudos.pratica.aplicacao.corrigir_aprovado import (
    CorrigirCard,
    ListarSuspensos,
    ReativarCard,
    ReativarConceito,
    SuspenderCard,
    SuspenderConceito,
)
from estudos.pratica.aplicacao.decidir_conceito_com_cards import (
    AprovarConceitoComCards,
    DescartarConceitoComCards,
)
from estudos.pratica.aplicacao.decidir_proposta_de_card import AprovarCard, DescartarCard
from estudos.pratica.aplicacao.desfazer_resposta import DesfazerResposta
from estudos.pratica.aplicacao.duvidas import (
    ConsultarDuvidas,
    DescartarDuvida,
    ReabrirDuvida,
    RegistrarDuvidas,
    ResolverDuvida,
    RestaurarDuvida,
)
from estudos.pratica.aplicacao.editar_card import EditarCard
from estudos.pratica.aplicacao.filas_dos_espacos import (
    ConsultarRevisaoDosEspacos,
    MudarMetaDoEspaco,
    SepararPorEspaco,
    soma_das_metas,
)
from estudos.pratica.aplicacao.foco import (
    ConsultarFoco,
    PorAreaEmFoco,
    PorCursoEmFoco,
    TirarAreaDoFoco,
    TirarCursoDoFoco,
)
from estudos.pratica.aplicacao.iniciar_sessao import IniciarSessao
from estudos.pratica.aplicacao.lembrete import (
    ConsultarLembrete,
    DesligarLembrete,
    EnviarLembrete,
    LigarLembrete,
    MandarAvisoDeTeste,
    MudarHoraDoLembrete,
)
from estudos.pratica.aplicacao.listar_cards import ListarCards
from estudos.pratica.aplicacao.listar_cards_do_conceito import ListarCardsDoConceito
from estudos.pratica.aplicacao.listar_propostas import ListarPropostas
from estudos.pratica.aplicacao.portas import (
    Agendador,
    EnviadorDeAvisos,
    RepositorioDaPolitica,
    RepositorioDeCards,
    RepositorioDeDuvidas,
    RepositorioDeLembrete,
    RepositorioDeMetas,
    RepositorioDeRevisoes,
    RepositorioDeTentativas,
    RepositorioDoFoco,
)
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.aplicacao.propor_cards_sem_repetir import ProporCardsSemRepetir
from estudos.pratica.aplicacao.propor_conceito_com_cards import ProporConceitoComCards
from estudos.pratica.aplicacao.responder_card import ResponderCard
from estudos.pratica.aplicacao.resumir_estudo import ResumirEstudo
from estudos.pratica.aplicacao.tentativas import (
    ConfirmarTentativas,
    ConsultarTentativas,
    CorrigirTentativa,
    DescartarTentativa,
    RegistrarTentativas,
    RestaurarTentativa,
)
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


@dataclass(frozen=True)
class Portas:
    """Tudo o que os casos de uso precisam de fora. Testes montam isto com fakes."""

    conceitos: RepositorioDeConceitos
    espacos: RepositorioDeEspacos
    fila: RepositorioDaFila
    prerequisitos: RepositorioDePrerequisitos
    cards: RepositorioDeCards
    revisoes: RepositorioDeRevisoes
    politica: RepositorioDaPolitica
    foco: RepositorioDoFoco
    metas: RepositorioDeMetas
    cursos: RepositorioDeCursos
    duvidas: RepositorioDeDuvidas
    lembretes: RepositorioDeLembrete
    enviador: EnviadorDeAvisos
    tentativas: RepositorioDeTentativas
    tentativas_publicadas: TentativasPublicadas
    resultados: RepositorioDeResultados
    despejos: RepositorioDeDespejos
    publicador: PublicadorDeEventos
    revisoes_publicadas: RevisoesPublicadas
    respostas: RepositorioDeRespostas
    agendador: Agendador
    relogio: Relogio
    ids: GeradorDeIds
    parametros: ParametrosDeRevisao


class CasosDeUso:
    """Os casos de uso dos contextos, ligados às mesmas portas (uma transação)."""

    def __init__(self, portas: Portas) -> None:
        self._portas = portas
        # Prática consulta e comanda Conhecimento só pelo que ele publica em `contratos`
        # (ADR 0005 e ADR 0025).
        self._consulta_de_conceitos = ConsultaDeConceitosPeloRepositorio(conceitos=portas.conceitos)
        self._consulta_de_espacos = ConsultaDeEspacosPeloRepositorio(espacos=portas.espacos)
        self._consulta_de_cursos = ConsultaDeCursosPeloRepositorio(cursos=portas.cursos)
        self._comandos_de_conceitos = ComandosDeConceitosPelosCasosDeUso(
            conceitos=portas.conceitos, ids=portas.ids
        )

    # Conhecimento
    def propor_conceito(self) -> ProporConceito:
        return ProporConceito(conceitos=self._portas.conceitos, ids=self._portas.ids)

    def aprovar_conceito(self) -> AprovarConceito:
        return AprovarConceito(conceitos=self._portas.conceitos)

    def editar_conceito(self) -> EditarConceito:
        return EditarConceito(conceitos=self._portas.conceitos)

    def listar_conceitos(self) -> ListarConceitos:
        return ListarConceitos(conceitos=self._portas.conceitos)

    # Espaços (ADR 0064)
    def listar_espacos(self) -> ListarEspacos:
        return ListarEspacos(espacos=self._portas.espacos, conceitos=self._portas.conceitos)

    def criar_espaco(self) -> CriarEspaco:
        return CriarEspaco(espacos=self._portas.espacos, ids=self._portas.ids)

    def renomear_espaco(self) -> RenomearEspaco:
        return RenomearEspaco(espacos=self._portas.espacos)

    def ordenar_espacos(self) -> OrdenarEspacos:
        return OrdenarEspacos(espacos=self._portas.espacos)

    def tirar_espaco(self) -> TirarEspaco:
        return TirarEspaco(espacos=self._portas.espacos, conceitos=self._portas.conceitos)

    def mover_area(self) -> MoverArea:
        return MoverArea(espacos=self._portas.espacos, conceitos=self._portas.conceitos)

    # Pré-requisitos (ADR 0062)
    def ligar_prerequisito(self) -> LigarPrerequisito:
        return LigarPrerequisito(
            prerequisitos=self._portas.prerequisitos, conceitos=self._portas.conceitos
        )

    def tirar_prerequisito(self) -> TirarPrerequisito:
        return TirarPrerequisito(prerequisitos=self._portas.prerequisitos)

    def ligar_prerequisitos_do_assistente(self) -> LigarPrerequisitosDoAssistente:
        return LigarPrerequisitosDoAssistente(
            prerequisitos=self._portas.prerequisitos, conceitos=self._portas.conceitos
        )

    def consultar_prerequisitos(self) -> ConsultarPrerequisitos:
        return ConsultarPrerequisitos(
            prerequisitos=self._portas.prerequisitos, conceitos=self._portas.conceitos
        )

    # Fila de aprendizado (ADR 0047): não toca em conceito nem em card.
    def registrar_na_fila(self) -> RegistrarNaFila:
        return RegistrarNaFila(
            fila=self._portas.fila,
            conceitos=self._portas.conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )

    def consultar_fila(self) -> ConsultarFila:
        return ConsultarFila(fila=self._portas.fila, conceitos=self._portas.conceitos)

    def mudar_item_da_fila(self) -> MudarItemDaFila:
        return MudarItemDaFila(fila=self._portas.fila)

    def descartar_item_da_fila(self) -> DescartarItemDaFila:
        return DescartarItemDaFila(fila=self._portas.fila, relogio=self._portas.relogio)

    def restaurar_item_da_fila(self) -> RestaurarItemDaFila:
        return RestaurarItemDaFila(fila=self._portas.fila)

    # Diário de dúvidas (ADR 0053): não mexe em card nem em agenda.
    def registrar_duvidas(self) -> RegistrarDuvidas:
        return RegistrarDuvidas(
            duvidas=self._portas.duvidas,
            conceitos=self._consulta_de_conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )

    def consultar_duvidas(self) -> ConsultarDuvidas:
        return ConsultarDuvidas(duvidas=self._portas.duvidas, conceitos=self._consulta_de_conceitos)

    def resolver_duvida(self) -> ResolverDuvida:
        return ResolverDuvida(duvidas=self._portas.duvidas, relogio=self._portas.relogio)

    def reabrir_duvida(self) -> ReabrirDuvida:
        return ReabrirDuvida(duvidas=self._portas.duvidas)

    def descartar_duvida(self) -> DescartarDuvida:
        return DescartarDuvida(duvidas=self._portas.duvidas, relogio=self._portas.relogio)

    def restaurar_duvida(self) -> RestaurarDuvida:
        return RestaurarDuvida(duvidas=self._portas.duvidas)

    # Caderno de erros (ADR 0054): registra, confirma e publica; a Avaliação conta.
    def registrar_tentativas(self) -> RegistrarTentativas:
        return RegistrarTentativas(
            tentativas=self._portas.tentativas,
            conceitos=self._consulta_de_conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
            calendario=self._portas.parametros,
        )

    def consultar_tentativas(self) -> ConsultarTentativas:
        return ConsultarTentativas(
            tentativas=self._portas.tentativas, conceitos=self._consulta_de_conceitos
        )

    def corrigir_tentativa(self) -> CorrigirTentativa:
        return CorrigirTentativa(
            tentativas=self._portas.tentativas, conceitos=self._consulta_de_conceitos
        )

    def confirmar_tentativas(self) -> ConfirmarTentativas:
        return ConfirmarTentativas(
            tentativas=self._portas.tentativas,
            conceitos=self._consulta_de_conceitos,
            publicador=self._portas.publicador,
            relogio=self._portas.relogio,
        )

    def descartar_tentativa(self) -> DescartarTentativa:
        return DescartarTentativa(
            tentativas=self._portas.tentativas,
            publicador=self._portas.publicador,
            relogio=self._portas.relogio,
        )

    def restaurar_tentativa(self) -> RestaurarTentativa:
        return RestaurarTentativa(tentativas=self._portas.tentativas)

    def consultar_erros(self) -> ConsultarErros:
        return ConsultarErros(
            publicadas=self._portas.tentativas_publicadas,
            resultados=self._portas.resultados,
            conceitos=self._consulta_de_conceitos,
            relogio=self._portas.relogio,
            calendario=self._portas.parametros,
        )

    # Lembrete de revisão (ADR 0055)
    def consultar_lembrete(self) -> ConsultarLembrete:
        return ConsultarLembrete(lembretes=self._portas.lembretes, enviador=self._portas.enviador)

    def mudar_hora_do_lembrete(self) -> MudarHoraDoLembrete:
        return MudarHoraDoLembrete(lembretes=self._portas.lembretes)

    def ligar_lembrete(self) -> LigarLembrete:
        return LigarLembrete(
            lembretes=self._portas.lembretes,
            enviador=self._portas.enviador,
            relogio=self._portas.relogio,
        )

    def desligar_lembrete(self) -> DesligarLembrete:
        return DesligarLembrete(lembretes=self._portas.lembretes)

    def mandar_aviso_de_teste(self) -> MandarAvisoDeTeste:
        return MandarAvisoDeTeste(lembretes=self._portas.lembretes, enviador=self._portas.enviador)

    def enviar_lembrete(self) -> EnviarLembrete:
        return EnviarLembrete(
            lembretes=self._portas.lembretes,
            enviador=self._portas.enviador,
            filas=self._filas_dos_espacos(),
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    # Prática
    def _filas_dos_espacos(self) -> SepararPorEspaco:
        return SepararPorEspaco(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            conceitos=self._consulta_de_conceitos,
            espacos=self._consulta_de_espacos,
            metas=self._portas.metas,
            foco=self._portas.foco,
            cursos=self._consulta_de_cursos,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def consultar_revisao_dos_espacos(self) -> ConsultarRevisaoDosEspacos:
        return ConsultarRevisaoDosEspacos(filas=self._filas_dos_espacos())

    def mudar_meta_do_espaco(self) -> MudarMetaDoEspaco:
        return MudarMetaDoEspaco(metas=self._portas.metas, espacos=self._consulta_de_espacos)

    def iniciar_sessao(self) -> IniciarSessao:
        return IniciarSessao(
            filas=self._filas_dos_espacos(),
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            espacos=self._consulta_de_espacos,
            revisoes=self._portas.revisoes,
            prerequisitos=self.consultar_prerequisitos(),
            tentativas=self._portas.tentativas,
            agendador=self._portas.agendador,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def desfazer_resposta(self) -> DesfazerResposta:
        return DesfazerResposta(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            publicador=self._portas.publicador,
            relogio=self._portas.relogio,
        )

    def responder_card(self) -> ResponderCard:
        return ResponderCard(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            agendador=self._portas.agendador,
            publicador=self._portas.publicador,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def aprovar_card(self) -> AprovarCard:
        return AprovarCard(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            relogio=self._portas.relogio,
        )

    def descartar_card(self) -> DescartarCard:
        return DescartarCard(cards=self._portas.cards)

    def propor_cards(self) -> ProporCards:
        return ProporCards(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )

    def propor_cards_sem_repetir(self) -> ProporCardsSemRepetir:
        # O pedido de um assistente: sem repetir e com limite por chamada (ADR 0027).
        return ProporCardsSemRepetir(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
            politica=self._aplicar_politica(),
        )

    # Aprovação automática (ADR 0042)
    def _aplicar_politica(self) -> AplicarPolitica:
        return AplicarPolitica(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            comandos=self._comandos_de_conceitos,
            politica=self._portas.politica,
            relogio=self._portas.relogio,
        )

    def consultar_automacao(self) -> ConsultarAutomacao:
        return ConsultarAutomacao(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            politica=self._portas.politica,
            relogio=self._portas.relogio,
        )

    def mudar_aprovacao_automatica(self) -> MudarAprovacaoAutomatica:
        return MudarAprovacaoAutomatica(
            politica=self._portas.politica, relogio=self._portas.relogio
        )

    def aprovar_tudo_da_fila(self) -> AprovarTudoDaFila:
        return AprovarTudoDaFila(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            comandos=self._comandos_de_conceitos,
            relogio=self._portas.relogio,
        )

    def desfazer_lote(self) -> DesfazerLote:
        return DesfazerLote(cards=self._portas.cards)

    def listar_cards(self) -> ListarCards:
        return ListarCards(cards=self._portas.cards)

    def contar_cards_por_conceito(self) -> ContarCardsPorConceito:
        return ContarCardsPorConceito(cards=self._portas.cards)

    def listar_cards_do_conceito(self) -> ListarCardsDoConceito:
        return ListarCardsDoConceito(
            cards=self._portas.cards, conceitos=self._consulta_de_conceitos
        )

    def editar_card(self) -> EditarCard:
        return EditarCard(cards=self._portas.cards)

    # Foco (ADR 0059)
    def consultar_foco(self) -> ConsultarFoco:
        return ConsultarFoco(foco=self._portas.foco, cursos=self._consulta_de_cursos)

    def por_curso_em_foco(self) -> PorCursoEmFoco:
        return PorCursoEmFoco(foco=self._portas.foco, cursos=self._consulta_de_cursos)

    def tirar_curso_do_foco(self) -> TirarCursoDoFoco:
        return TirarCursoDoFoco(foco=self._portas.foco)

    def por_area_em_foco(self) -> PorAreaEmFoco:
        return PorAreaEmFoco(foco=self._portas.foco, conceitos=self._consulta_de_conceitos)

    def tirar_area_do_foco(self) -> TirarAreaDoFoco:
        return TirarAreaDoFoco(foco=self._portas.foco)

    # O que já foi aprovado (ADR 0031)
    def suspender_conceito(self) -> SuspenderConceito:
        return SuspenderConceito(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    def reativar_conceito(self) -> ReativarConceito:
        return ReativarConceito(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    def suspender_card(self) -> SuspenderCard:
        return SuspenderCard(cards=self._portas.cards)

    def reativar_card(self) -> ReativarCard:
        return ReativarCard(cards=self._portas.cards)

    def corrigir_card(self) -> CorrigirCard:
        return CorrigirCard(
            cards=self._portas.cards, ids=self._portas.ids, relogio=self._portas.relogio
        )

    def listar_suspensos(self) -> ListarSuspensos:
        return ListarSuspensos(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    # O que está guardado (ADR 0045)
    def consultar_arquivo(self) -> ConsultarArquivo:
        return ConsultarArquivo(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    def arquivar_areas(self) -> ArquivarAreas:
        return ArquivarAreas(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            relogio=self._portas.relogio,
        )

    def trazer_de_volta(self) -> TrazerDeVolta:
        return TrazerDeVolta(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    # Conferência por um segundo modelo (ADR 0046)
    def listar_para_conferir(self) -> ListarParaConferir:
        return ListarParaConferir(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            politica=self._portas.politica,
            # De que despejo cada card saiu é a Ingestão que sabe.
            fontes=TextosDosCards(despejos=self._portas.despejos),
        )

    def dar_parecer(self) -> DarParecer:
        return DarParecer(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            comandos=self._comandos_de_conceitos,
            politica=self._portas.politica,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )

    # Conceito e cards de uma vez (ADR 0025)
    def aprovar_conceito_com_cards(self) -> AprovarConceitoComCards:
        return AprovarConceitoComCards(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            comandos=self._comandos_de_conceitos,
            relogio=self._portas.relogio,
        )

    def descartar_conceito_com_cards(self) -> DescartarConceitoComCards:
        return DescartarConceitoComCards(
            cards=self._portas.cards, comandos=self._comandos_de_conceitos
        )

    def propor_conceito_com_cards(self) -> ProporConceitoComCards:
        return ProporConceitoComCards(
            cards=self._portas.cards,
            conceitos=self._consulta_de_conceitos,
            comandos=self._comandos_de_conceitos,
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )

    def listar_propostas(self) -> ListarPropostas:
        return ListarPropostas(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    def consultar_conceitos(self) -> ConsultarConceitos:
        return ConsultarConceitos(cards=self._portas.cards, conceitos=self._consulta_de_conceitos)

    # Leitura do que foi estudado (ADR 0043)
    def consultar_revisoes(self) -> ConsultarRevisoes:
        return ConsultarRevisoes(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            conceitos=self._consulta_de_conceitos,
            filas=self._filas_dos_espacos(),
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def contar_revisoes_por_dia(self) -> ContarRevisoesPorDia:
        return ContarRevisoesPorDia(
            revisoes=self._portas.revisoes,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def consultar_historico(self) -> ConsultarHistorico:
        return ConsultarHistorico(
            revisoes=self._portas.revisoes,
            conceitos=self._consulta_de_conceitos,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    def resumir_estudo(self) -> ResumirEstudo:
        return ResumirEstudo(
            cards=self._portas.cards,
            revisoes=self._portas.revisoes,
            conceitos=self._consulta_de_conceitos,
            relogio=self._portas.relogio,
            parametros=self._portas.parametros,
        )

    # Avaliação: só lê o que os outros publicam (ADR 0005 e ADR 0049).
    def consultar_progresso(self) -> ConsultarProgresso:
        return ConsultarProgresso(
            publicadas=self._portas.revisoes_publicadas,
            respostas=self._portas.respostas,
            conceitos=self._consulta_de_conceitos,
            cards=ConsultaDeCardsPeloRepositorio(cards=self._portas.cards),
            relogio=self._portas.relogio,
            calendario=self._portas.parametros,
            # Até o Progresso se separar por espaço, vale a soma (ADR 0064, entrega 2).
            meta_de_novos=soma_das_metas(
                self._portas.metas, self._consulta_de_espacos, self._portas.parametros
            ),
        )

    def consultar_evidencia(self) -> ConsultarEvidencia:
        return ConsultarEvidencia(
            publicadas=self._portas.revisoes_publicadas,
            respostas=self._portas.respostas,
            tentativas_publicadas=self._portas.tentativas_publicadas,
            resultados=self._portas.resultados,
            conceitos=self._consulta_de_conceitos,
            prerequisitos=self.consultar_prerequisitos(),
            relogio=self._portas.relogio,
            calendario=self._portas.parametros,
        )

    def consultar_retrospectiva(self) -> ConsultarRetrospectiva:
        return ConsultarRetrospectiva(
            publicadas=self._portas.revisoes_publicadas,
            respostas=self._portas.respostas,
            conceitos=self._consulta_de_conceitos,
            relogio=self._portas.relogio,
            calendario=self._portas.parametros,
        )

    # Currículo (ADR 0061)
    def listar_cursos(self) -> ListarCursos:
        return ListarCursos(cursos=self._portas.cursos)

    def criar_curso(self) -> CriarCurso:
        return CriarCurso(
            cursos=self._portas.cursos, ids=self._portas.ids, relogio=self._portas.relogio
        )

    def editar_curso(self) -> EditarCurso:
        return EditarCurso(cursos=self._portas.cursos)

    def remover_curso(self) -> RemoverCurso:
        return RemoverCurso(cursos=self._portas.cursos, relogio=self._portas.relogio)

    def restaurar_curso(self) -> RestaurarCurso:
        return RestaurarCurso(cursos=self._portas.cursos)

    def adicionar_modulo(self) -> AdicionarModulo:
        return AdicionarModulo(cursos=self._portas.cursos, ids=self._portas.ids)

    def renomear_modulo(self) -> RenomearModulo:
        return RenomearModulo(cursos=self._portas.cursos)

    def remover_modulo(self) -> RemoverModulo:
        return RemoverModulo(cursos=self._portas.cursos, relogio=self._portas.relogio)

    def restaurar_modulo(self) -> RestaurarModulo:
        return RestaurarModulo(cursos=self._portas.cursos)

    def adicionar_material(self) -> AdicionarMaterial:
        return AdicionarMaterial(cursos=self._portas.cursos, ids=self._portas.ids)

    def editar_material(self) -> EditarMaterial:
        return EditarMaterial(cursos=self._portas.cursos)

    def remover_material(self) -> RemoverMaterial:
        return RemoverMaterial(cursos=self._portas.cursos, relogio=self._portas.relogio)

    def restaurar_material(self) -> RestaurarMaterial:
        return RestaurarMaterial(cursos=self._portas.cursos)

    def ligar_conceitos(self) -> LigarConceitos:
        return LigarConceitos(cursos=self._portas.cursos, conceitos=self._consulta_de_conceitos)

    def registrar_curso(self) -> RegistrarCurso:
        return RegistrarCurso(
            cursos=self._portas.cursos, ids=self._portas.ids, relogio=self._portas.relogio
        )

    # Ingestão
    def listar_despejos(self) -> ListarDespejos:
        return ListarDespejos(
            despejos=self._portas.despejos,
            calendario=self._portas.parametros,
            relogio=self._portas.relogio,
        )

    def registrar_despejo(self) -> RegistrarDespejo:
        # A Ingestão só enxerga os outros contextos pelo que eles publicam (ADR 0029).
        # `parametros` sabe em que dia de estudo cai um instante: é o calendário dela.
        return RegistrarDespejo(
            despejos=self._portas.despejos,
            calendario=self._portas.parametros,
            conceitos=self._comandos_de_conceitos,
            cards=ComandosDeCardsPelosCasosDeUso(propor=self.propor_cards_sem_repetir()),
            ids=self._portas.ids,
            relogio=self._portas.relogio,
        )


class Aplicacao:
    """Abre uma transação do Postgres por requisição e entrega os casos de uso dela.

    Saiu do `with` sem erro: confirma. Saiu com erro: desfaz tudo (ADR 0022 e ADR 0023).
    """

    def __init__(
        self,
        *,
        fabrica: sessionmaker[Session],
        relogio: Relogio,
        ids: GeradorDeIds,
        agendador: Agendador,
        parametros: ParametrosDeRevisao,
        publicador_da_sessao: Callable[[Session], PublicadorDeEventos] = PublicadorNoOutbox,
        enviador: EnviadorDeAvisos | None = None,
    ) -> None:
        self._fabrica = fabrica
        self._relogio = relogio
        self._ids = ids
        self._agendador = agendador
        self._parametros = parametros
        self._publicador_da_sessao = publicador_da_sessao
        self._enviador = enviador or SemEnvio()

    @contextmanager
    def transacao(self) -> Iterator[CasosDeUso]:
        with self._fabrica.begin() as sessao:
            yield CasosDeUso(
                Portas(
                    conceitos=RepositorioDeConceitosPostgres(sessao),
                    espacos=RepositorioDeEspacosPostgres(sessao),
                    fila=RepositorioDaFilaPostgres(sessao),
                    prerequisitos=RepositorioDePrerequisitosPostgres(sessao),
                    cards=RepositorioDeCardsPostgres(sessao),
                    revisoes=RepositorioDeRevisoesPostgres(sessao),
                    politica=RepositorioDaPoliticaPostgres(sessao),
                    foco=RepositorioDoFocoPostgres(sessao),
                    metas=RepositorioDeMetasPostgres(sessao),
                    cursos=RepositorioDeCursosPostgres(sessao),
                    duvidas=RepositorioDeDuvidasPostgres(sessao),
                    lembretes=RepositorioDeLembretePostgres(sessao),
                    enviador=self._enviador,
                    tentativas=RepositorioDeTentativasPostgres(sessao),
                    tentativas_publicadas=TentativasPublicadasNoOutbox(sessao),
                    resultados=RepositorioDeResultadosPostgres(sessao),
                    despejos=RepositorioDeDespejosPostgres(sessao),
                    publicador=self._publicador_da_sessao(sessao),
                    revisoes_publicadas=RevisoesPublicadasNoOutbox(sessao),
                    respostas=RepositorioDeRespostasPostgres(sessao),
                    agendador=self._agendador,
                    relogio=self._relogio,
                    ids=self._ids,
                    parametros=self._parametros,
                )
            )


def _enviador(configuracao: Configuracao, relogio: Relogio) -> EnviadorDeAvisos:
    """Sem a chave ou sem endereço público (desenvolvimento), o lembrete fica indisponível."""
    chave, contato = configuracao.chave_do_lembrete, configuracao.contato_do_lembrete
    if chave is None or contato is None:
        return SemEnvio()
    return EnviadorWebPush(chave_privada=chave, contato=contato, relogio=relogio)


def montar_aplicacao(configuracao: Configuracao) -> Aplicacao:
    """A aplicação de verdade: banco da configuração, relógio e acaso do sistema, FSRS."""
    relogio = RelogioDoSistema()
    return Aplicacao(
        fabrica=criar_fabrica_de_sessoes(criar_engine(configuracao.banco_url)),
        relogio=relogio,
        enviador=_enviador(configuracao, relogio),
        ids=GeradorDeIdsAleatorios(),
        agendador=AgendadorFsrs(retencao_desejada=configuracao.retencao_desejada),
        parametros=configuracao.parametros_de_revisao(),
    )
