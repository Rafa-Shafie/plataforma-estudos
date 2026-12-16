"""Ferramentas MCP do caderno de erros (ADR 0054).

Há ferramenta para registrar e para consultar; confirmar, corrigir e descartar são só na PWA. O
texto das `DESCRICAO_*` e de cada `description` é o que o assistente lê.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import date
from typing import Annotated, Any, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.entrada.tentativa import TentativaOut, tentativa_out
from estudos.pratica.aplicacao.tentativas import (
    MAXIMO_DE_TENTATIVAS_POR_PEDIDO,
    MAXIMO_NA_CONSULTA_DE_TENTATIVAS,
    ConsultarTentativas,
    DesfechoDaTentativa,
    PedidoDeTentativa,
    RegistrarTentativas,
)
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TipoDeErro

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
# Repetir a mesma chamada não duplica nada: a mesma questão fica como está.
SO_ANOTA = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DE_REGISTRAR = (
    "Registra o resultado de questões de fixação, lista, simulado ou prova que o Rafael fez, a "
    "partir do resultado ou do gabarito que ele mandar. Uma entrada por questão, com o conceito "
    "que ela cobra. NUNCA inclua o enunciado, as alternativas nem a resposta: só o conceito, se "
    "acertou e o tipo do erro. Antes, use consultar_conceitos para achar o conceito; se ele não "
    "existe, proponha com registrar_despejo (conceito sem cards) e use o id de "
    "conceitos_criados. Não "
    "invente resultado nem confiança: o tipo de erro que você não souber fica de fora. "
    "Nada conta até ele confirmar na PWA; diga isso. Desfechos: criada; ja_registrada (a mesma "
    "questão do mesmo dia já está lá); descartada (ele recusou: não insista). "
    f"No máximo {MAXIMO_DE_TENTATIVAS_POR_PEDIDO} questões por vez."
)
DESCRICAO_DE_CONSULTAR = (
    "O caderno de erros do Rafael: os resultados que esperam confirmação, os confirmados e os "
    "descartados, por lista, simulado ou prova. Sem enunciados. Só lê."
)


class CasosDeUsoDeTentativasNoMcp(Protocol):
    def registrar_tentativas(self) -> RegistrarTentativas: ...

    def consultar_tentativas(self) -> ConsultarTentativas: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeTentativasNoMcp]]


class QuestaoIn(BaseModel):
    questao: int = Field(description="O número da questão na lista ou na prova.")
    conceito_id: UUID = Field(description="O id de um conceito, de consultar_conceitos.")
    acertou: bool
    tipo_de_erro: TipoDeErro | None = Field(
        default=None,
        description=(
            "Só quando errou: lacuna (não sabia), confusao (trocou por outro conceito), "
            "aplicacao (sabia a teoria e errou ao usar), interpretacao (entendeu errado a "
            "pergunta) ou descuido (pressa ou atenção)."
        ),
    )
    confianca: Confianca | None = Field(
        default=None, description="Só se ele disser o quanto tinha certeza."
    )


class AnotacaoDeTentativaOut(BaseModel):
    desfecho: DesfechoDaTentativa
    tentativa: TentativaOut


class AnotacoesDeTentativaOut(BaseModel):
    anotacoes: list[AnotacaoDeTentativaOut]


class CadernoOut(BaseModel):
    esperando_confirmacao: list[TentativaOut]
    confirmadas: list[TentativaOut]
    descartadas: list[TentativaOut] = Field(description="O que ele recusou: não registre de novo.")
    ficaram_de_fora: int = Field(description="Quantas não couberam na resposta.")


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_CONSULTAR, annotations=SO_LEITURA)
    def consultar_tentativas() -> CadernoOut:
        with transacao() as casos:
            caderno = casos.consultar_tentativas().executar(limite=MAXIMO_NA_CONSULTA_DE_TENTATIVAS)
        return CadernoOut(
            esperando_confirmacao=[tentativa_out(t) for t in caderno.propostas],
            confirmadas=[tentativa_out(t) for t in caderno.confirmadas],
            descartadas=[tentativa_out(t) for t in caderno.descartadas],
            ficaram_de_fora=caderno.ficaram_de_fora,
        )

    @servidor.tool(description=DESCRICAO_DE_REGISTRAR, annotations=SO_ANOTA)
    def registrar_tentativa(
        fonte: Annotated[Fonte, Field(description="De onde são as questões.")],
        atividade: Annotated[
            str,
            Field(description="O nome, igual nas próximas vezes (ex.: 'Lista 2 de redes')."),
        ],
        questoes: Annotated[tuple[QuestaoIn, ...], Field(min_length=1)],
        feita_em: Annotated[
            date | None,
            Field(description="O dia em que ele fez (AAAA-MM-DD). Sem ele, hoje."),
        ] = None,
    ) -> AnotacoesDeTentativaOut:
        with transacao() as casos:
            registros = casos.registrar_tentativas().executar(
                [
                    PedidoDeTentativa(
                        fonte=fonte,
                        atividade=atividade,
                        questao=q.questao,
                        conceito_id=ConceitoId(q.conceito_id),
                        acertou=q.acertou,
                        tipo_de_erro=q.tipo_de_erro,
                        confianca=q.confianca,
                        feita_em=feita_em,
                    )
                    for q in questoes
                ]
            )
        return AnotacoesDeTentativaOut(
            anotacoes=[
                AnotacaoDeTentativaOut(desfecho=r.desfecho, tentativa=tentativa_out(r.tentativa))
                for r in registros
            ]
        )
