"""Rotas REST de Conhecimento (ADR 0010 e ADR 0023).

Só traduzem HTTP para os casos de uso e de volta: nenhuma regra de negócio mora aqui.
A transação de cada requisição é aberta na própria rota (`with transacao() as casos:`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from estudos.conhecimento.adaptadores.entrada.item_da_fila import ItemDaFilaOut, item_da_fila_out
from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import AprovarConceito
from estudos.conhecimento.aplicacao.editar_conceito import EditarConceito
from estudos.conhecimento.aplicacao.erros import (
    AreaSemConceito,
    CicloDePrerequisitos,
    ConceitoNaoEncontrado,
    EspacoNaoEncontrado,
    EspacoNaoPodeSair,
    ItemDaFilaNaoEncontrado,
    ItensDemaisNaFila,
    NomeDeEspacoRepetido,
    OrdemDeEspacosInvalida,
    PrerequisitoNaoEncontrado,
    PrerequisitosDemais,
)
from estudos.conhecimento.aplicacao.espacos import (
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
    RestaurarItemDaFila,
)
from estudos.conhecimento.aplicacao.listar_conceitos import ListarConceitos
from estudos.conhecimento.aplicacao.prerequisitos import (
    ConceitoLigado,
    ConsultarPrerequisitos,
    LigarPrerequisito,
    TirarPrerequisito,
)
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.conhecimento.dominio.erros import (
    DadoPessoalNaFila,
    ItemDaFilaInvalido,
    NomeDeConceitoInvalido,
    NomeDeEspacoInvalido,
    TransicaoDeConceitoInvalida,
)
from estudos.conhecimento.dominio.fila_de_aprendizado import Andamento, ItemId, Prioridade

# Erro de regra → status HTTP. A plataforma monta a resposta (ADR 0023). Erro novo entra aqui.
ERROS_HTTP: Mapping[type[Exception], int] = {
    ConceitoNaoEncontrado: 404,
    TransicaoDeConceitoInvalida: 409,
    NomeDeConceitoInvalido: 422,
    ItemDaFilaNaoEncontrado: 404,
    ItensDemaisNaFila: 422,
    ItemDaFilaInvalido: 422,
    DadoPessoalNaFila: 422,
    CicloDePrerequisitos: 409,
    PrerequisitoNaoEncontrado: 404,
    PrerequisitosDemais: 422,
    EspacoNaoEncontrado: 404,
    AreaSemConceito: 404,
    NomeDeEspacoRepetido: 409,
    EspacoNaoPodeSair: 409,
    NomeDeEspacoInvalido: 422,
    OrdemDeEspacosInvalida: 422,
}


class CasosDeUsoDeConhecimento(Protocol):
    """Os casos de uso que as rotas chamam. Quem os entrega é a raiz de composição."""

    def propor_conceito(self) -> ProporConceito: ...

    def aprovar_conceito(self) -> AprovarConceito: ...

    def editar_conceito(self) -> EditarConceito: ...

    def listar_conceitos(self) -> ListarConceitos: ...

    def consultar_fila(self) -> ConsultarFila: ...

    def mudar_item_da_fila(self) -> MudarItemDaFila: ...

    def descartar_item_da_fila(self) -> DescartarItemDaFila: ...

    def restaurar_item_da_fila(self) -> RestaurarItemDaFila: ...

    def ligar_prerequisito(self) -> LigarPrerequisito: ...

    def tirar_prerequisito(self) -> TirarPrerequisito: ...

    def consultar_prerequisitos(self) -> ConsultarPrerequisitos: ...

    def listar_espacos(self) -> ListarEspacos: ...

    def criar_espaco(self) -> CriarEspaco: ...

    def renomear_espaco(self) -> RenomearEspaco: ...

    def ordenar_espacos(self) -> OrdenarEspacos: ...

    def tirar_espaco(self) -> TirarEspaco: ...

    def mover_area(self) -> MoverArea: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeConhecimento]]


class ConceitoNovoIn(BaseModel):
    nome: str
    area: str | None = None
    nivel: NivelDoConceito | None = None


class ConceitoEditadoIn(BaseModel):
    nome: str
    area: str | None = None
    nivel: NivelDoConceito | None = None


class ConceitoCriadoOut(BaseModel):
    id: UUID


class ConceitoOut(BaseModel):
    id: UUID
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao
    nivel: NivelDoConceito | None


class MudancaNaFilaIn(BaseModel):
    """O que não vier fica como está."""

    prioridade: Prioridade | None = None
    andamento: Andamento | None = None


class ConceitoLigadoOut(BaseModel):
    id: UUID
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao


class PrerequisitosDoConceitoOut(BaseModel):
    precisa_de: list[ConceitoLigadoOut]
    base_para: list[ConceitoLigadoOut]
    tirados: list[ConceitoLigadoOut]


class AreaDoEspacoOut(BaseModel):
    area: str
    conceitos: int


class EspacoOut(BaseModel):
    """Um espaço e as áreas dele (ADR 0064). A área que não estiver em nenhum é do padrão."""

    id: UUID
    nome: str
    padrao: bool
    areas: list[AreaDoEspacoOut]


class NomeDoEspacoIn(BaseModel):
    nome: str


class EspacoCriadoOut(BaseModel):
    id: UUID


class OrdemDosEspacosIn(BaseModel):
    ids: list[UUID]


class AreaParaMoverIn(BaseModel):
    area: str


def _ligados(conceitos: Sequence[ConceitoLigado]) -> list[ConceitoLigadoOut]:
    return [
        ConceitoLigadoOut(id=c.conceito_id, nome=c.nome, area=c.area, situacao=c.situacao)
        for c in conceitos
    ]


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Conhecimento"])

    @router.post("/conceitos", status_code=201)
    def propor_conceito(pedido: ConceitoNovoIn) -> ConceitoCriadoOut:
        """Propõe um conceito. Ele nasce *proposto* e só vale depois de aprovado (ADR 0019)."""
        with transacao() as casos:
            conceito_id = casos.propor_conceito().executar(
                nome=pedido.nome, area=pedido.area, nivel=pedido.nivel
            )
        return ConceitoCriadoOut(id=conceito_id)

    @router.get("/conceitos")
    def listar_conceitos(situacao: SituacaoDeAprovacao) -> list[ConceitoOut]:
        """Os conceitos numa situação, por nome (ex.: os propostos, para aprovar)."""
        with transacao() as casos:
            conceitos = casos.listar_conceitos().executar(situacao=situacao)
        return [
            ConceitoOut(
                id=c.conceito_id, nome=c.nome, area=c.area, situacao=c.situacao, nivel=c.nivel
            )
            for c in conceitos
        ]

    @router.post("/conceitos/{conceito_id}/aprovar", status_code=204)
    def aprovar_conceito(conceito_id: UUID) -> None:
        """Aprova só o conceito. Os cards dele continuam esperando (veja `aprovar-com-cards`)."""
        with transacao() as casos:
            casos.aprovar_conceito().executar(conceito_id=ConceitoId(conceito_id))

    @router.put("/conceitos/{conceito_id}", status_code=204)
    def editar_conceito(conceito_id: UUID, pedido: ConceitoEditadoIn) -> None:
        """Corrige nome, área e nível. Só enquanto o conceito está proposto (ADR 0024)."""
        with transacao() as casos:
            casos.editar_conceito().executar(
                conceito_id=ConceitoId(conceito_id),
                nome=pedido.nome,
                area=pedido.area,
                nivel=pedido.nivel,
            )

    @router.get("/conceitos/{conceito_id}/prerequisitos")
    def consultar_prerequisitos(conceito_id: UUID) -> PrerequisitosDoConceitoOut:
        """Do que o conceito precisa, para o que ele é base e o que foi tirado (ADR 0062)."""
        with transacao() as casos:
            ligacoes = casos.consultar_prerequisitos().do_conceito(ConceitoId(conceito_id))
        return PrerequisitosDoConceitoOut(
            precisa_de=_ligados(ligacoes.precisa_de),
            base_para=_ligados(ligacoes.base_para),
            tirados=_ligados(ligacoes.tirados),
        )

    @router.put("/conceitos/{conceito_id}/prerequisitos/{prerequisito_id}", status_code=204)
    def ligar_prerequisito(conceito_id: UUID, prerequisito_id: UUID) -> None:
        """Liga, ou devolve a ligação tirada. Recusa o ciclo."""
        with transacao() as casos:
            casos.ligar_prerequisito().executar(
                conceito_id=ConceitoId(conceito_id),
                prerequisito_id=ConceitoId(prerequisito_id),
            )

    @router.post(
        "/conceitos/{conceito_id}/prerequisitos/{prerequisito_id}/remover", status_code=204
    )
    def tirar_prerequisito(conceito_id: UUID, prerequisito_id: UUID) -> None:
        """Tira a ligação, que fica guardada; o assistente não a recria."""
        with transacao() as casos:
            casos.tirar_prerequisito().executar(
                conceito_id=ConceitoId(conceito_id),
                prerequisito_id=ConceitoId(prerequisito_id),
            )

    @router.get("/fila-de-aprendizado")
    def consultar_fila_de_aprendizado() -> list[ItemDaFilaOut]:
        """O que falta estudar, na ordem, e depois os descartados (ADRs 0047 e 0050)."""
        with transacao() as casos:
            fila = casos.consultar_fila().executar()
        return [item_da_fila_out(item) for item in (*fila.itens, *fila.descartados)]

    @router.patch("/fila-de-aprendizado/{item_id}", status_code=204)
    def mudar_item_da_fila(item_id: UUID, pedido: MudancaNaFilaIn) -> None:
        """Muda a prioridade ou o andamento. Não cria conceito nem card."""
        with transacao() as casos:
            casos.mudar_item_da_fila().executar(
                item_id=ItemId(item_id),
                prioridade=pedido.prioridade,
                andamento=pedido.andamento,
            )

    @router.post("/fila-de-aprendizado/{item_id}/descartar", status_code=204)
    def descartar_item_da_fila(item_id: UUID) -> None:
        """Tira da fila e guarda no histórico; o assistente não recria (ADR 0050)."""
        with transacao() as casos:
            casos.descartar_item_da_fila().executar(item_id=ItemId(item_id))

    @router.post("/fila-de-aprendizado/{item_id}/restaurar", status_code=204)
    def restaurar_item_da_fila(item_id: UUID) -> None:
        """Devolve à fila um item descartado."""
        with transacao() as casos:
            casos.restaurar_item_da_fila().executar(item_id=ItemId(item_id))

    # --- espaços (ADR 0064) ---

    @router.get("/espacos")
    def listar_espacos() -> list[EspacoOut]:
        """Os espaços, na ordem do Rafael, com as áreas que têm conceito."""
        with transacao() as casos:
            espacos = casos.listar_espacos().executar()
        return [
            EspacoOut(
                id=e.espaco_id,
                nome=e.nome,
                padrao=e.padrao,
                areas=[AreaDoEspacoOut(area=a.area, conceitos=a.conceitos) for a in e.areas],
            )
            for e in espacos
        ]

    @router.post("/espacos", status_code=201)
    def criar_espaco(pedido: NomeDoEspacoIn) -> EspacoCriadoOut:
        """Cria um espaço, que já fica com a área de mesmo nome."""
        with transacao() as casos:
            espaco_id = casos.criar_espaco().executar(nome=pedido.nome)
        return EspacoCriadoOut(id=espaco_id)

    @router.put("/espacos/ordem", status_code=204)
    def ordenar_espacos(pedido: OrdemDosEspacosIn) -> None:
        """A nova ordem, com todos os espaços."""
        with transacao() as casos:
            casos.ordenar_espacos().executar(espaco_ids=[EspacoId(i) for i in pedido.ids])

    @router.put("/espacos/{espaco_id}/nome", status_code=204)
    def renomear_espaco(espaco_id: UUID, pedido: NomeDoEspacoIn) -> None:
        """Muda o nome. As áreas ficam onde estão."""
        with transacao() as casos:
            casos.renomear_espaco().executar(espaco_id=EspacoId(espaco_id), nome=pedido.nome)

    @router.post("/espacos/{espaco_id}/remover", status_code=204)
    def tirar_espaco(espaco_id: UUID) -> None:
        """Só sai um espaço vazio, e nunca o padrão."""
        with transacao() as casos:
            casos.tirar_espaco().executar(espaco_id=EspacoId(espaco_id))

    @router.put("/espacos/{espaco_id}/areas", status_code=204)
    def mover_area(espaco_id: UUID, pedido: AreaParaMoverIn) -> None:
        """Traz uma área para este espaço, com os conceitos e os cards dela."""
        with transacao() as casos:
            casos.mover_area().executar(area=pedido.area, espaco_id=EspacoId(espaco_id))

    # Descartar o conceito leva junto os cards propostos dele: a rota mora em Prática (ADR 0025).

    return router
