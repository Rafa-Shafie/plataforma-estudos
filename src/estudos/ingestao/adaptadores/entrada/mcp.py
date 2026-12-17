"""Ferramentas MCP da Ingestão: registrar um despejo e listar os feitos (ADR 0029 e 0043).

Só traduz a chamada para o caso de uso e de volta: nenhuma regra de negócio mora aqui. O texto
de `DESCRICAO_DO_DESPEJO` e de cada `description` é o que o assistente lê. Não use docstring para
isso: o recuo do código iria junto.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import date, datetime
from typing import Annotated, Any, Literal, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.compartilhado.pagina import ITENS_POR_PAGINA
from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.ingestao.aplicacao.listar_despejos import ListarDespejos
from estudos.ingestao.aplicacao.registrar_despejo import (
    CardsParaConceito,
    ConceitoNovoDoDespejo,
    RegistrarDespejo,
)
from estudos.pratica.contratos.card import CardProposto

# Repetir a mesma chamada não duplica nada (ADR 0027).
SO_PROPOE = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DO_DESPEJO = (
    "Guarda o que o Rafael lembra de uma aula e propõe o que saiu disso, tudo ou nada. "
    "Antes, use consultar_conceitos: para o que já existe, mande os cards em "
    "cards_para_conceitos; em conceitos_novos vai só o que ainda não existe. "
    "Depois de uma prova, guarde assunto e dúvida, nunca o enunciado nem dado pessoal. "
    "Se o Rafael ligou a aprovação automática, o que passa nas conferências entra direto na "
    "revisão; o resto espera por ele na aba Aprovar. Marque duvidoso no card cujo verso você não "
    "tem certeza. Com a conferência ligada, o que passaria direto espera um segundo modelo "
    "(aguardando_conferencia): não diga que entrou. Informe em modelo o seu nome de modelo. "
    "Diga a ele quantos entraram, quantos esperam a conferência e quantos ficaram, e por quê. "
    "O mesmo texto no mesmo dia não registra de novo; para acrescentar cards, use propor_cards. "
    "Se ele ainda não estudou o assunto, não é despejo: use registrar_na_fila_de_aprendizado."
)


SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)

DESCRICAO_DE_DESPEJOS = (
    "Os despejos que o Rafael registrou num período, com id, instante e quantas propostas saíram "
    "de cada um. É a evidência de que houve um despejo. O texto não vem."
)


class CasosDeUsoDeIngestaoNoMcp(Protocol):
    def registrar_despejo(self) -> RegistrarDespejo: ...

    def listar_despejos(self) -> ListarDespejos: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeIngestaoNoMcp]]


DESCRICAO_DO_TIPO = (
    "pergunta_resposta (o padrão), multipla_escolha ou termo. "
    "multipla_escolha: frente é o enunciado, verso explica a alternativa certa, e vão "
    "alternativas e correta; escreva a questão você mesmo, nunca copie de lista, simulado ou "
    "prova. termo: frente é a palavra, verso é o que é, e vão como_funciona e onde_aparece."
)


class CardDoDespejoIn(BaseModel):
    frente: str = Field(description="A pergunta que o Rafael tenta responder de memória.")
    verso: str = Field(description="A resposta.")
    duvidoso: bool = Field(
        default=False,
        description=(
            "Marque quando não tiver certeza do verso: o card espera o Rafael conferir. "
            "Nunca faz um card entrar."
        ),
    )
    tipo: Literal["pergunta_resposta", "multipla_escolha", "termo"] = Field(
        default="pergunta_resposta", description=DESCRICAO_DO_TIPO
    )
    alternativas: list[str] | None = Field(
        default=None,
        description="Só em multipla_escolha: de 3 a 5 alternativas, diferentes entre si.",
    )
    correta: int | None = Field(
        default=None,
        description="Só em multipla_escolha: a posição da alternativa certa, a partir de 0.",
    )
    como_funciona: str | None = Field(
        default=None, description="Só em termo: como o mecanismo funciona."
    )
    onde_aparece: str | None = Field(
        default=None, description="Só em termo: onde o Rafael vai encontrá-lo na prática."
    )

    def detalhes(self) -> dict[str, Any]:
        campos = {
            "alternativas": self.alternativas,
            "correta": self.correta,
            "como_funciona": self.como_funciona,
            "onde_aparece": self.onde_aparece,
        }
        return {nome: valor for nome, valor in campos.items() if valor is not None}


class ConceitoNovoIn(BaseModel):
    nome: str = Field(
        description=(
            "Uma ideia só, sobre a qual dá para fazer de 3 a 10 perguntas curtas: "
            '"Rotação em AVL", não "Árvores". "Merge Sort" e "Quick Sort" são dois conceitos, '
            "nunca um."
        )
    )
    area: str | None = Field(
        default=None,
        description=(
            'O assunto que agrupa o conceito, como "Árvores" ou "Ordenação", nunca o nome da '
            "disciplina. Reuse as áreas que já existem."
        ),
    )
    nivel: NivelDoConceito | None = Field(
        default=None,
        description=(
            "Até onde o conceito vai: `basico` (o esperado de um júnior numa entrevista), "
            "`intermediario` (usa com autonomia e explica trade-offs) ou `avancado` (explica o "
            "mecanismo por dentro e os limites)."
        ),
    )
    cards: list[CardDoDespejoIn] = Field(default_factory=list)


class CardsDeConceitoExistenteIn(BaseModel):
    conceito_id: UUID = Field(description="Obtido em consultar_conceitos.")
    cards: list[CardDoDespejoIn] = Field(min_length=1)


class ConceitoReaproveitadoOut(BaseModel):
    conceito_id: UUID
    nome: str


class CardRetidoNoDespejoOut(BaseModel):
    card_id: UUID
    motivo: str


class DespejoOut(BaseModel):
    despejo_id: UUID
    ja_registrado: bool = Field(
        description="O mesmo texto já tinha entrado hoje: nada novo foi criado."
    )
    conceitos_criados: list[UUID]
    conceitos_reaproveitados: list[ConceitoReaproveitadoOut] = Field(
        description=(
            "Enviados como novos, mas já existiam com o mesmo nome e área: os cards foram para "
            "eles. Avise o Rafael."
        )
    )
    card_ids: list[UUID]
    frentes_repetidas: list[str] = Field(
        description="Ficaram de fora: o conceito já tinha um card com a mesma frente."
    )
    entraram_na_revisao: list[UUID] = Field(
        description="Aprovados pela política do Rafael. Vazio com a automação desligada."
    )
    retidos: list[CardRetidoNoDespejoOut] = Field(
        description="Seguraram na fila por uma conferência. Os demais criados também esperam."
    )
    aguardando_conferencia: list[UUID] = Field(
        description="Ainda não entraram: esperam um segundo modelo conferir."
    )


class DespejoFeitoOut(BaseModel):
    despejo_id: UUID
    dia_de_estudo: date
    registrado_em: datetime
    conceitos: int = Field(description="Conceitos novos que saíram dele.")
    cards: int


class DespejosOut(BaseModel):
    gerado_em: datetime
    fuso: str = "America/Sao_Paulo"
    de: date
    ate: date
    total: int
    pagina: int
    paginas: int
    despejos: list[DespejoFeitoOut]


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_DESPEJOS, annotations=SO_LEITURA)
    def consultar_despejos(
        de: Annotated[
            date | None, Field(description="Primeiro dia de estudo. Vazio: os últimos 7 dias.")
        ] = None,
        ate: Annotated[date | None, Field(description="Último dia de estudo. Vazio: hoje.")] = None,
        pagina: int = 1,
        por_pagina: Annotated[int, Field(description="De 1 a 200.")] = ITENS_POR_PAGINA,
    ) -> DespejosOut:
        with transacao() as casos:
            feitos = casos.listar_despejos().executar(
                de=de, ate=ate, pagina=pagina, por_pagina=por_pagina
            )
        return DespejosOut(
            gerado_em=feitos.gerado_em,
            de=feitos.periodo.de,
            ate=feitos.periodo.ate,
            total=feitos.despejos.total,
            pagina=feitos.despejos.numero,
            paginas=feitos.despejos.paginas,
            despejos=[
                DespejoFeitoOut.model_validate(d, from_attributes=True)
                for d in feitos.despejos.itens
            ],
        )

    @servidor.tool(description=DESCRICAO_DO_DESPEJO, annotations=SO_PROPOE)
    def registrar_despejo(
        texto: Annotated[
            str, Field(description="O que o Rafael lembrou, como ele escreveu, sem completar.")
        ],
        conceitos_novos: tuple[ConceitoNovoIn, ...] = (),
        cards_para_conceitos: tuple[CardsDeConceitoExistenteIn, ...] = (),
        modelo: Annotated[
            str | None,
            Field(
                description=(
                    "O nome do modelo que escreveu os cards, como você se identifica. "
                    "Fica registrado."
                )
            ),
        ] = None,
    ) -> DespejoOut:
        with transacao() as casos:
            registrado = casos.registrar_despejo().executar(
                texto=texto,
                conceitos_novos=[
                    ConceitoNovoDoDespejo(
                        nome=novo.nome,
                        area=novo.area,
                        nivel=novo.nivel,
                        cards=_pedidos(novo.cards, modelo),
                    )
                    for novo in conceitos_novos
                ],
                cards_para_conceitos=[
                    CardsParaConceito(
                        conceito_id=ConceitoId(lote.conceito_id),
                        cards=_pedidos(lote.cards, modelo),
                    )
                    for lote in cards_para_conceitos
                ],
            )
        return DespejoOut(
            despejo_id=registrado.despejo_id,
            ja_registrado=registrado.ja_registrado,
            conceitos_criados=list(registrado.conceito_ids),
            conceitos_reaproveitados=[
                ConceitoReaproveitadoOut(conceito_id=c.conceito_id, nome=c.nome)
                for c in registrado.conceitos_reaproveitados
            ],
            card_ids=list(registrado.card_ids),
            frentes_repetidas=list(registrado.frentes_repetidas),
            entraram_na_revisao=list(registrado.aprovados),
            retidos=[
                CardRetidoNoDespejoOut(card_id=r.card_id, motivo=r.motivo)
                for r in registrado.retidos
            ],
            aguardando_conferencia=list(registrado.aguardando),
        )


def _pedidos(cards: list[CardDoDespejoIn], modelo: str | None) -> tuple[CardProposto, ...]:
    return tuple(
        CardProposto(
            frente=c.frente,
            verso=c.verso,
            tipo=c.tipo,
            detalhes=c.detalhes(),
            duvidoso=c.duvidoso,
            modelo=modelo,
        )
        for c in cards
    )
