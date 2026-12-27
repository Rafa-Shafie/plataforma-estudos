"""Ferramentas MCP que só leem o que foi estudado (ADR 0043).

Só traduzem a chamada para o caso de uso e de volta. Nenhuma devolve o verso de um card. O texto
das `DESCRICAO_*` e de cada `description` é o que o assistente lê.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import date, datetime
from typing import Annotated, Any, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.compartilhado.pagina import ITENS_POR_PAGINA
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.consultar_historico import ConsultarHistorico
from estudos.pratica.aplicacao.consultar_revisoes import ConsultarRevisoes
from estudos.pratica.aplicacao.resumir_estudo import ResumirEstudo
from estudos.pratica.contratos.nota import Nota

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)

FUSO = "America/Sao_Paulo"

DESCRICAO_DE_REVISOES = (
    "O que o Rafael tem para revisar: vencidos, novos que cabem hoje e o que está agendado para "
    "os próximos dias, por conceito. Não traz perguntas nem respostas. Estar vencido ou "
    "agendado não quer dizer que foi revisado: para isso use consultar_historico."
)
DESCRICAO_DE_HISTORICO = (
    "As revisões que o Rafael fez num período, uma a uma, com id e instante: é a evidência de "
    "que a revisão aconteceu. Em páginas."
)
DESCRICAO_DE_RESUMO = (
    "Contagens do que foi revisado num período: por dia, por nota e por área, onde houve mais "
    '"errei" e "difícil", quantos cards entraram na revisão (sozinhos ou pelo Rafael) e a '
    "situação dos cards. São contagens da plataforma, não domínio nem retenção: não estime "
    "nenhum dos dois a partir delas."
)

Area = Annotated[str, Field(description="Parte do nome da área. Vazio: todas.")]
De = Annotated[date | None, Field(description="Primeiro dia de estudo. Vazio: os últimos 7 dias.")]
Ate = Annotated[date | None, Field(description="Último dia de estudo. Vazio: hoje.")]


class CasosDeUsoDeLeituraNoMcp(Protocol):
    def consultar_revisoes(self) -> ConsultarRevisoes: ...

    def consultar_historico(self) -> ConsultarHistorico: ...

    def resumir_estudo(self) -> ResumirEstudo: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeLeituraNoMcp]]


class RevisoesDoConceitoOut(BaseModel):
    conceito_id: UUID
    nome: str
    area: str | None
    vencidos: int
    aguardando: int = Field(description="Voltam ainda hoje, mais tarde.")
    novos_na_fila: int
    vencido_desde: date | None


class DiaPrevistoOut(BaseModel):
    dia_de_estudo: date
    cards: int


class RevisoesOut(BaseModel):
    gerado_em: datetime
    fuso: str = FUSO
    dia_de_estudo: date = Field(description="O dia de estudo vira às 03:00.")
    vencidos: int
    aguardando: int
    proximo_vencimento: datetime | None
    feitas_hoje: int
    limite_de_novos_por_dia: int = Field(
        description="Meta diária de cards novos, somando os espaços; o Rafael pode passar dela."
    )
    novos_disponiveis_hoje: int = Field(description="No app inteiro, mesmo com filtro.")
    novos_na_fila: int
    conceitos: list[RevisoesDoConceitoOut] = Field(
        description="Na ordem da plataforma: o vencimento mais antigo primeiro."
    )
    proximos_dias: list[DiaPrevistoOut] = Field(description="Sem os cards novos.")


class RevisaoFeitaOut(BaseModel):
    revisao_id: UUID
    card_id: UUID
    conceito_id: UUID
    conceito: str
    area: str | None
    nota: Nota
    revisada_em: datetime
    dia_de_estudo: date
    primeira_vez: bool


class HistoricoOut(BaseModel):
    gerado_em: datetime
    fuso: str = FUSO
    de: date
    ate: date
    historico_desde: date | None = Field(
        description="Antes deste dia não há dados, o que é diferente de zero revisões."
    )
    total: int
    pagina: int
    paginas: int
    revisoes: list[RevisaoFeitaOut]


class DiaDeRevisoesOut(BaseModel):
    dia_de_estudo: date
    revisoes: int
    novos: int


class AreaRevisadaOut(BaseModel):
    area: str | None
    revisoes: int
    errei: int
    dificil: int


class ConceitoDificilOut(BaseModel):
    conceito_id: UUID
    nome: str
    area: str | None
    revisoes: int
    errei: int
    dificil: int


class CardDificilOut(BaseModel):
    card_id: UUID
    conceito_id: UUID
    frente: str
    revisoes: int
    errei: int
    dificil: int


class EntradasOut(BaseModel):
    pela_politica: int = Field(description="Entraram sozinhos, pela aprovação automática.")
    pelo_rafael: int = Field(description="O Rafael aprovou, um a um ou a fila inteira.")
    pela_conferencia: int = Field(
        description="Entraram depois do parecer de um segundo modelo, com a conferência ligada."
    )


class SituacaoDosCardsOut(BaseModel):
    ativos: int
    esperando_aprovacao: int
    descartados: int
    suspensos: int = Field(description="Aprovados que o Rafael tirou da revisão.")
    arquivados: int = Field(
        description="Guardados pelo Rafael para depois: não os sugira nem conte como pendência."
    )


class NotasOut(BaseModel):
    errei: int
    dificil: int
    bom: int
    facil: int


class ResumoOut(BaseModel):
    gerado_em: datetime
    fuso: str = FUSO
    de: date
    ate: date
    historico_desde: date | None = Field(
        description="Antes deste dia não há dados, o que é diferente de zero revisões."
    )
    revisoes: int
    cards_novos_iniciados: int
    por_nota: NotasOut
    por_dia: list[DiaDeRevisoesOut]
    por_area: list[AreaRevisadaOut]
    conceitos_com_mais_dificuldade: list[ConceitoDificilOut]
    cards_com_mais_dificuldade: list[CardDificilOut]
    entraram_no_periodo: EntradasOut = Field(
        description="Cards que passaram a valer no período, no app inteiro, mesmo com filtro."
    )
    cards_agora: SituacaoDosCardsOut = Field(description="Como estão agora, não no período.")


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_REVISOES, annotations=SO_LEITURA)
    def consultar_revisoes(
        area: Area = "",
        conceito_id: UUID | None = None,
        dias: Annotated[int, Field(description="Quantos dias à frente, de 1 a 60.")] = 7,
    ) -> RevisoesOut:
        with transacao() as casos:
            panorama = casos.consultar_revisoes().executar(
                area=area,
                conceito_id=None if conceito_id is None else ConceitoId(conceito_id),
                dias=dias,
            )
        return RevisoesOut(
            gerado_em=panorama.gerado_em,
            dia_de_estudo=panorama.dia_de_estudo,
            vencidos=panorama.vencidos,
            aguardando=panorama.aguardando,
            proximo_vencimento=panorama.proximo_vencimento,
            feitas_hoje=panorama.feitas_hoje,
            limite_de_novos_por_dia=panorama.meta_de_novos_por_dia,
            novos_disponiveis_hoje=panorama.novos_disponiveis_hoje,
            novos_na_fila=panorama.novos_na_fila,
            conceitos=[
                RevisoesDoConceitoOut.model_validate(c, from_attributes=True)
                for c in panorama.conceitos
            ],
            proximos_dias=[
                DiaPrevistoOut.model_validate(d, from_attributes=True)
                for d in panorama.proximos_dias
            ],
        )

    @servidor.tool(description=DESCRICAO_DE_HISTORICO, annotations=SO_LEITURA)
    def consultar_historico(
        de: De = None,
        ate: Ate = None,
        area: Area = "",
        conceito_id: UUID | None = None,
        pagina: int = 1,
        por_pagina: Annotated[int, Field(description="De 1 a 200.")] = ITENS_POR_PAGINA,
    ) -> HistoricoOut:
        with transacao() as casos:
            historico = casos.consultar_historico().executar(
                de=de,
                ate=ate,
                area=area,
                conceito_id=None if conceito_id is None else ConceitoId(conceito_id),
                pagina=pagina,
                por_pagina=por_pagina,
            )
        return HistoricoOut(
            gerado_em=historico.gerado_em,
            de=historico.periodo.de,
            ate=historico.periodo.ate,
            historico_desde=historico.historico_desde,
            total=historico.revisoes.total,
            pagina=historico.revisoes.numero,
            paginas=historico.revisoes.paginas,
            revisoes=[
                RevisaoFeitaOut(
                    revisao_id=r.revisao_id,
                    card_id=r.card_id,
                    conceito_id=r.conceito_id,
                    conceito=r.conceito,
                    area=r.area,
                    nota=r.nota,
                    revisada_em=r.revisada_em,
                    dia_de_estudo=r.dia_de_estudo,
                    primeira_vez=r.era_nova,
                )
                for r in historico.revisoes.itens
            ],
        )

    @servidor.tool(description=DESCRICAO_DE_RESUMO, annotations=SO_LEITURA)
    def resumo_de_estudo(de: De = None, ate: Ate = None, area: Area = "") -> ResumoOut:
        with transacao() as casos:
            resumo = casos.resumir_estudo().executar(de=de, ate=ate, area=area)
        return ResumoOut(
            gerado_em=resumo.gerado_em,
            de=resumo.periodo.de,
            ate=resumo.periodo.ate,
            historico_desde=resumo.historico_desde,
            revisoes=resumo.revisoes,
            cards_novos_iniciados=resumo.cards_novos_iniciados,
            por_nota=NotasOut(
                errei=resumo.por_nota[Nota.ERREI],
                dificil=resumo.por_nota[Nota.DIFICIL],
                bom=resumo.por_nota[Nota.BOM],
                facil=resumo.por_nota[Nota.FACIL],
            ),
            por_dia=[
                DiaDeRevisoesOut.model_validate(d, from_attributes=True) for d in resumo.por_dia
            ],
            por_area=[
                AreaRevisadaOut.model_validate(a, from_attributes=True) for a in resumo.por_area
            ],
            conceitos_com_mais_dificuldade=[
                ConceitoDificilOut.model_validate(c, from_attributes=True)
                for c in resumo.conceitos_com_mais_dificuldade
            ],
            cards_com_mais_dificuldade=[
                CardDificilOut.model_validate(c, from_attributes=True)
                for c in resumo.cards_com_mais_dificuldade
            ],
            entraram_no_periodo=EntradasOut.model_validate(resumo.entraram, from_attributes=True),
            cards_agora=SituacaoDosCardsOut.model_validate(resumo.cards, from_attributes=True),
        )
