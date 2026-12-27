"""Portas de saída de Prática (ADR 0003 e ADR 0007)."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from datetime import date, datetime
from enum import StrEnum
from typing import Protocol

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.curriculo.contratos.curso import CursoId
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.contratos.tentativa import TentativaId
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card, SituacaoDoCard, VersaoAnterior
from estudos.pratica.dominio.duvida import Duvida, DuvidaId
from estudos.pratica.dominio.foco import Foco
from estudos.pratica.dominio.lembrete import Aviso, InscricaoDeAviso, Lembrete
from estudos.pratica.dominio.politica_de_aprovacao import PoliticaDeAprovacao
from estudos.pratica.dominio.revisao import Revisao
from estudos.pratica.dominio.tentativa import Tentativa


class Agendador(Protocol):
    """Decide quando o card vence de novo. Hoje o FSRS fica por trás desta porta (fatia 2)."""

    def agendar(
        self,
        estado: EstadoDeAgenda | None,
        nota: Nota,
        instante: datetime,
    ) -> EstadoDeAgenda:
        """Nova agenda depois de uma resposta. `estado` é None na primeira revisão do card."""
        ...

    def previa(
        self, estado: EstadoDeAgenda | None, instante: datetime
    ) -> Mapping[Nota, EstadoDeAgenda]:
        """A agenda que cada nota daria, sem gravar nada (ADR 0032)."""
        ...


class RepositorioDeCards(Protocol):
    """As listas deixam de fora o que está no Arquivo, salvo as que dizem o contrário."""

    def obter(self, card_id: CardId) -> Card | None: ...

    def salvar(self, card: Card) -> None: ...

    def listar_vencidos(self, *, agora: datetime, fim_do_dia_de_estudo: datetime) -> Sequence[Card]:
        """Cards ativos já respondidos e vencidos, do vencimento mais antigo (ADR 0020).

        Agenda por dia vence se cair antes do fim do dia de estudo; por hora, se cair até agora.
        """
        ...

    def vencimentos_aguardando(
        self, *, agora: datetime, fim_do_dia_de_estudo: datetime
    ) -> Sequence[datetime]:
        """Quando vence cada card que ainda vence hoje, mais tarde, do mais cedo ao mais tarde.

        São os cards ativos com agenda por hora que vencem depois de agora e antes do fim do
        dia de estudo (`Card.esta_aguardando`).
        """
        ...

    def listar_novos(self, *, limite: int) -> Sequence[Card]:
        """Até `limite` cards ativos nunca respondidos, do mais antigo (por criação)."""
        ...

    def listar_por_situacao(self, *, situacao: SituacaoDoCard) -> Sequence[Card]:
        """Os cards naquela situação, do mais antigo (por criação) ao mais novo; empate pelo id."""
        ...

    def listar_do_conceito(
        self, *, conceito_id: ConceitoId, situacao: SituacaoDoCard
    ) -> Sequence[Card]:
        """Os cards do conceito naquela situação, do mais antigo (por criação); empate pelo id.

        Inclui os do Arquivo: eles continuam contando para não repetir (ADR 0045).
        """
        ...

    def listar_arquivados(self) -> Sequence[Card]:
        """Tudo o que está no Arquivo, do mais antigo (por criação) ao mais novo."""
        ...

    def travar_propostas(self) -> None:
        """Até o fim da transação, ninguém mais confere repetição e propõe ao mesmo tempo."""
        ...

    def guardar_versao(self, versao: VersaoAnterior) -> None: ...

    def versoes_do_conceito(self, conceito_id: ConceitoId) -> Sequence[VersaoAnterior]:
        """O que os cards do conceito diziam antes de corrigidos, da mais antiga à mais nova."""
        ...


class RepositorioDaPolitica(Protocol):
    def obter(self) -> PoliticaDeAprovacao:
        """Sem nada guardado, a política está desligada."""
        ...

    def salvar(self, politica: PoliticaDeAprovacao) -> None: ...


class RepositorioDoFoco(Protocol):
    """As áreas e os cursos em foco (ADR 0059 e ADR 0061)."""

    def obter(self) -> Foco:
        """Sem nada guardado, o foco está vazio."""
        ...

    def incluir(self, area: str) -> None:
        """Incluir de novo a mesma área não duplica."""
        ...

    def retirar(self, area: str) -> None:
        """Retirar uma área que não está no foco não muda nada."""
        ...

    def incluir_curso(self, curso_id: CursoId) -> None:
        """Incluir de novo o mesmo curso não duplica."""
        ...

    def retirar_curso(self, curso_id: CursoId) -> None:
        """Retirar um curso que não está no foco não muda nada."""
        ...


class RepositorioDeMetas(Protocol):
    """A meta de cards novos por dia de cada espaço (ADR 0064)."""

    def obter(self) -> Mapping[EspacoId, int]:
        """Só as que o Rafael já escolheu; as outras ficam de fora."""
        ...

    def salvar(self, espaco_id: EspacoId, meta: int) -> None:
        """Salvar de novo substitui."""
        ...


class FontesDosCards(Protocol):
    def textos(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        """O texto de onde cada card saiu (o despejo). Quem não tem fonte fica de fora."""
        ...


class RepositorioDeRevisoes(Protocol):
    """As consultas ignoram as revisões anuladas: elas não contam (ADR 0032)."""

    def registrar(self, revisao: Revisao) -> None: ...

    def obter(self, revisao_id: RevisaoId) -> Revisao | None:
        """Qualquer revisão, anulada ou não."""
        ...

    def ultima_valida(self) -> Revisao | None:
        """A resposta mais recente que não foi anulada, de qualquer card."""
        ...

    def anular(self, revisao: Revisao) -> None:
        """Guarda que a revisão foi anulada (`anulada_em` preenchido). Nada é apagado."""
        ...

    def contar_aquecimentos_no_dia(self, dia_de_estudo: date) -> int:
        """Quantas respostas do dia foram no aquecimento (ADR 0062)."""
        ...

    def ultimas_dos_conceitos(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Revisao]:
        """A revisão mais recente de cada card respondido nesses conceitos, sem ordem certa."""
        ...

    def contar_novas_no_dia(self, dia_de_estudo: date) -> int:
        """Quantos cards foram respondidos pela primeira vez naquele dia de estudo."""
        ...

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Revisao]:
        """As revisões dos dias de estudo de `de` a `ate`, os dois incluídos.

        Da mais antiga para a mais nova (pelo instante); empate pelo id.
        """
        ...

    def primeiro_dia_de_estudo(self) -> date | None:
        """O dia de estudo da revisão mais antiga, ou None se nunca houve revisão."""
        ...


class RepositorioDeDuvidas(Protocol):
    """O diário de dúvidas (ADR 0053)."""

    def travar(self) -> None:
        """Até o fim da transação, ninguém mais confere repetição e anota ao mesmo tempo."""
        ...

    def obter(self, duvida_id: DuvidaId) -> Duvida | None: ...

    def salvar(self, duvida: Duvida) -> None: ...

    def listar(self) -> Sequence[Duvida]:
        """Todas, inclusive descartadas, da mais antiga à mais nova; empate pelo id."""
        ...


class RepositorioDeTentativas(Protocol):
    """O caderno de erros (ADR 0054)."""

    def travar(self) -> None:
        """Segura o caderno até o fim da transação, para dois pedidos não se cruzarem."""
        ...

    def obter(self, tentativa_id: TentativaId) -> Tentativa | None: ...

    def salvar(self, tentativa: Tentativa) -> None: ...

    def listar(self) -> Sequence[Tentativa]:
        """Todas, inclusive as descartadas, por dia, atividade e número da questão."""
        ...


class RepositorioDeLembrete(Protocol):
    """A hora do lembrete e os aparelhos ligados (ADR 0055)."""

    def obter(self) -> Lembrete:
        """O guardado, ou o padrão. Segura a linha até o fim da transação."""
        ...

    def salvar(self, lembrete: Lembrete) -> None: ...

    def inscricoes(self) -> Sequence[InscricaoDeAviso]:
        """Da mais antiga para a mais nova."""
        ...

    def guardar_inscricao(self, inscricao: InscricaoDeAviso, *, em: datetime) -> None:
        """Guardar de novo o mesmo endereço atualiza, sem duplicar."""
        ...

    def remover_inscricao(self, endereco: str) -> None: ...


class ResultadoDoEnvio(StrEnum):
    ENTREGUE = "entregue"
    EXPIRADA = "expirada"
    """O serviço de avisos diz que o aparelho não existe mais."""
    FALHOU = "falhou"


class EnviadorDeAvisos(Protocol):
    @property
    def chave_publica(self) -> str | None:
        """A chave com que o aparelho se inscreve, ou `None` se não dá para mandar avisos."""
        ...

    def enviar(self, inscricao: InscricaoDeAviso, aviso: Aviso) -> ResultadoDoEnvio: ...
