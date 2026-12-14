"""Registrar, consultar e mudar a fila de aprendizado (ADR 0047), com fakes."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

import pytest

from estudos.conhecimento.aplicacao.erros import ItemDaFilaNaoEncontrado, ItensDemaisNaFila
from estudos.conhecimento.aplicacao.fila_de_aprendizado import (
    MAXIMO_DE_ITENS_POR_PEDIDO,
    ConsultarFila,
    DescartarItemDaFila,
    Desfecho,
    FilaConsultada,
    MudarItemDaFila,
    PedidoDeAprendizado,
    RegistrarNaFila,
    Registro,
    RestaurarItemDaFila,
)
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.erros import DadoPessoalNaFila
from estudos.conhecimento.dominio.fila_de_aprendizado import (
    Andamento,
    ItemId,
    Prioridade,
    TipoDeOrigem,
)
from tests.conhecimento.aplicacao.fakes import (
    RepositorioDaFilaEmMemoria,
    RepositorioDeConceitosEmMemoria,
)
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.pratica.aplicacao.cenario import MEIO_DIA


class Cenario:
    def __init__(self) -> None:
        self.fila = RepositorioDaFilaEmMemoria()
        self.conceitos = RepositorioDeConceitosEmMemoria()
        self.relogio = RelogioFixo(MEIO_DIA)
        self.ids = GeradorDeIdsSequencial()

    def registrar(self, *pedidos: PedidoDeAprendizado) -> tuple[Registro, ...]:
        registrar = RegistrarNaFila(
            fila=self.fila, conceitos=self.conceitos, ids=self.ids, relogio=self.relogio
        )
        return registrar.executar(pedidos)

    def consultar(self) -> ConsultarFila:
        return ConsultarFila(fila=self.fila, conceitos=self.conceitos)

    def mudar(self) -> MudarItemDaFila:
        return MudarItemDaFila(fila=self.fila)

    def descartar(self, item_id: ItemId) -> None:
        DescartarItemDaFila(fila=self.fila, relogio=self.relogio).executar(item_id=item_id)

    def restaurar(self, item_id: ItemId) -> None:
        RestaurarItemDaFila(fila=self.fila).executar(item_id=item_id)

    def descartados(self) -> list[str]:
        return [item.nome for item in self.consultar().executar().descartados]

    def nomes(self) -> list[str]:
        return _nomes(self.consultar().executar())


def _nomes(fila: FilaConsultada) -> list[str]:
    return [item.nome for item in fila.itens]


def _pedido(
    nome: str = "Idempotência",
    area: str = "Sistemas Distribuídos",
    *,
    prioridade: Prioridade = Prioridade.MEDIA,
    contexto: str = "O webhook pode chegar duas vezes.",
    aprofundar: bool = False,
    confirmo_que_e_diferente: bool = False,
) -> PedidoDeAprendizado:
    return PedidoDeAprendizado(
        nome=nome,
        area=area,
        prioridade=prioridade,
        origem_tipo=TipoDeOrigem.PROJETO,
        origem_detalhe="automações",
        contexto=contexto,
        aprofundar=aprofundar,
        confirmo_que_e_diferente=confirmo_que_e_diferente,
    )


def test_registrar_guarda_tudo_com_a_data_e_sem_criar_conceito() -> None:
    cenario = Cenario()

    [registro] = cenario.registrar(_pedido(prioridade=Prioridade.ALTA))

    assert registro.desfecho is Desfecho.CRIADO
    [item] = cenario.consultar().executar().itens
    assert item == registro.item
    assert (item.nome, item.area, item.prioridade, item.andamento) == (
        "Idempotência",
        "Sistemas Distribuídos",
        Prioridade.ALTA,
        Andamento.PENDENTE,
    )
    assert (item.origem_tipo, item.origem_detalhe) == (TipoDeOrigem.PROJETO, "automações")
    assert item.registrado_em == MEIO_DIA
    assert item.conceito_id is None
    assert cenario.conceitos.obter(ConceitoId(item.item_id)) is None


def test_registrar_de_novo_nao_duplica_nem_muda_a_prioridade_dele() -> None:
    cenario = Cenario()
    [primeiro] = cenario.registrar(_pedido(prioridade=Prioridade.BAIXA))

    [segundo] = cenario.registrar(_pedido("idempotencia", prioridade=Prioridade.ALTA))

    assert segundo.desfecho is Desfecho.JA_NA_FILA
    assert segundo.item == primeiro.item
    assert len(cenario.nomes()) == 1


def test_o_mesmo_assunto_duas_vezes_no_mesmo_pedido_entra_uma_vez() -> None:
    cenario = Cenario()

    registros = cenario.registrar(_pedido(), _pedido("Idempotências"))

    assert [r.desfecho for r in registros] == [Desfecho.CRIADO, Desfecho.JA_NA_FILA]
    assert len(cenario.nomes()) == 1


def test_nome_parecido_nao_entra_e_diz_com_o_que_se_parece() -> None:
    cenario = Cenario()
    cenario.registrar(_pedido())

    [registro] = cenario.registrar(_pedido("Idempotência em APIs"))

    assert registro.desfecho is Desfecho.PARECIDO
    assert registro.nome == "Idempotência em APIs"
    assert registro.item is not None
    assert registro.item.nome == "Idempotência"
    assert len(cenario.nomes()) == 1


def test_parecido_confirmado_como_outro_assunto_entra() -> None:
    cenario = Cenario()
    cenario.registrar(_pedido())

    [registro] = cenario.registrar(_pedido("Idempotência em APIs", confirmo_que_e_diferente=True))

    assert registro.desfecho is Desfecho.CRIADO
    assert len(cenario.nomes()) == 2


def test_confirmar_que_e_diferente_nao_duplica_o_que_e_igual() -> None:
    cenario = Cenario()
    cenario.registrar(_pedido())

    [registro] = cenario.registrar(_pedido(confirmo_que_e_diferente=True))

    assert registro.desfecho is Desfecho.JA_NA_FILA
    assert len(cenario.nomes()) == 1


def test_aprofundar_reabre_o_estudado_sem_criar_outro() -> None:
    cenario = Cenario()
    [primeiro] = cenario.registrar(_pedido())
    assert primeiro.item is not None
    cenario.mudar().executar(item_id=primeiro.item.item_id, andamento=Andamento.ESTUDADO)

    [registro] = cenario.registrar(
        _pedido(contexto="Falta a chave de idempotência.", aprofundar=True)
    )

    assert registro.desfecho is Desfecho.REABERTO
    assert registro.item is not None
    assert registro.item.item_id == primeiro.item.item_id
    assert registro.item.andamento is Andamento.PENDENTE
    assert registro.item.aprofundamento == "Falta a chave de idempotência."
    assert registro.item.contexto == "O webhook pode chegar duas vezes."
    assert len(cenario.nomes()) == 1


def test_aprofundar_o_que_esta_pendente_so_anota() -> None:
    cenario = Cenario()
    cenario.registrar(_pedido())

    [registro] = cenario.registrar(_pedido(contexto="Falta o retry.", aprofundar=True))

    assert registro.desfecho is Desfecho.APROFUNDADO
    assert registro.item is not None
    assert registro.item.aprofundamento == "Falta o retry."


def test_conceito_que_ja_existe_aparece_no_item_e_nao_e_recriado() -> None:
    cenario = Cenario()
    heap = Conceito.propor(id=ConceitoId(UUID(int=900)), nome="Heap", area="Árvores")
    cenario.conceitos.salvar(heap)

    [registro] = cenario.registrar(_pedido("heap", "Árvores"))

    assert registro.desfecho is Desfecho.CRIADO
    assert registro.item is not None
    assert registro.item.conceito_id == heap.id


def test_conceito_criado_depois_tambem_aparece() -> None:
    cenario = Cenario()
    cenario.registrar(_pedido("Webhooks", "Backend"))
    conceito = Conceito.propor(
        id=ConceitoId(UUID(int=900)), nome="Webhooks", area="Integração de Sistemas"
    )
    cenario.conceitos.salvar(conceito)

    [item] = cenario.consultar().executar().itens

    # Só há um conceito com esse nome: a área diferente não esconde.
    assert item.conceito_id == conceito.id


def test_com_dois_conceitos_de_mesmo_nome_vale_o_da_mesma_area_e_na_duvida_nenhum() -> None:
    cenario = Cenario()
    for numero, area in ((900, "Árvores"), (901, "Sistemas Operacionais")):
        cenario.conceitos.salvar(
            Conceito.propor(id=ConceitoId(UUID(int=numero)), nome="Heap", area=area)
        )
    cenario.registrar(_pedido("Heap", "Sistemas Operacionais"))
    cenario.registrar(_pedido("Heap", "Memória", confirmo_que_e_diferente=True))

    por_area = {item.area: item.conceito_id for item in cenario.consultar().executar().itens}

    assert por_area == {"Sistemas Operacionais": ConceitoId(UUID(int=901)), "Memória": None}


def test_conceito_descartado_nao_conta() -> None:
    cenario = Cenario()
    conceito = Conceito.propor(id=ConceitoId(UUID(int=900)), nome="Heap", area="Árvores")
    conceito.descartar()
    cenario.conceitos.salvar(conceito)

    [registro] = cenario.registrar(_pedido("Heap", "Árvores"))

    assert registro.item is not None
    assert registro.item.conceito_id is None


def test_um_pedido_com_item_invalido_nao_grava_nenhum() -> None:
    cenario = Cenario()

    with pytest.raises(DadoPessoalNaFila):
        cenario.registrar(_pedido(), _pedido("Webhooks", contexto="Falar com a@b.com"))

    assert cenario.nomes() == []


def test_um_pedido_tem_limite_de_itens() -> None:
    cenario = Cenario()
    pedidos = [_pedido(f"Assunto {n}") for n in range(MAXIMO_DE_ITENS_POR_PEDIDO + 1)]

    with pytest.raises(ItensDemaisNaFila):
        cenario.registrar(*pedidos)

    assert cenario.nomes() == []


def test_a_consulta_ordena_por_prioridade_e_mantem_a_baixa() -> None:
    cenario = Cenario()
    cenario.registrar(_pedido("Webhooks", prioridade=Prioridade.BAIXA))
    cenario.relogio.avancar(timedelta(minutes=1))
    cenario.registrar(_pedido("Métodos HTTP", prioridade=Prioridade.ALTA))
    cenario.relogio.avancar(timedelta(minutes=1))
    cenario.registrar(_pedido("Validação de dados", prioridade=Prioridade.MEDIA))

    assert cenario.nomes() == ["Métodos HTTP", "Validação de dados", "Webhooks"]


def test_a_consulta_filtra_e_diz_quantos_ficaram_de_fora() -> None:
    cenario = Cenario()
    cenario.registrar(
        _pedido("Webhooks", "Integração", prioridade=Prioridade.ALTA),
        _pedido("Métodos HTTP", "Protocolos Web", prioridade=Prioridade.ALTA),
        _pedido("Deduplicação", "Engenharia de Dados"),
    )
    consultar = cenario.consultar()
    [primeiro, *_] = consultar.executar().itens
    cenario.mudar().executar(item_id=primeiro.item_id, andamento=Andamento.ESTUDADO)

    estudados = consultar.executar(andamentos={Andamento.ESTUDADO})
    assert _nomes(estudados) == [primeiro.nome]
    assert len(consultar.executar(prioridade=Prioridade.ALTA).itens) == 2
    assert _nomes(consultar.executar(termo="protocolos")) == ["Métodos HTTP"]
    assert _nomes(consultar.executar(termo="DEDUPLICACAO")) == ["Deduplicação"]
    cortada = consultar.executar(limite=1)
    assert (len(cortada.itens), cortada.ficaram_de_fora) == (1, 2)


def test_mudar_so_o_que_foi_pedido() -> None:
    cenario = Cenario()
    [registro] = cenario.registrar(_pedido(prioridade=Prioridade.BAIXA))
    assert registro.item is not None

    cenario.mudar().executar(item_id=registro.item.item_id, prioridade=Prioridade.ALTA)
    cenario.mudar().executar(item_id=registro.item.item_id, andamento=Andamento.EM_ESTUDO)

    [item] = cenario.consultar().executar().itens
    assert (item.prioridade, item.andamento) == (Prioridade.ALTA, Andamento.EM_ESTUDO)


def test_mudar_item_que_nao_existe() -> None:
    with pytest.raises(ItemDaFilaNaoEncontrado):
        Cenario().mudar().executar(item_id=ItemId(UUID(int=404)), prioridade=Prioridade.ALTA)


def test_o_descartado_sai_da_fila_e_fica_no_historico() -> None:
    cenario = Cenario()
    [webhooks, _] = cenario.registrar(_pedido("Webhooks"), _pedido("Métodos HTTP", "Web"))

    cenario.descartar(webhooks.item.item_id)

    assert cenario.nomes() == ["Métodos HTTP"]
    [descartado] = cenario.consultar().executar(termo="http", limite=1).descartados
    assert (descartado.nome, descartado.descartado_em) == ("Webhooks", MEIO_DIA)


def test_restaurar_devolve_o_item_com_o_andamento_que_tinha() -> None:
    cenario = Cenario()
    [registro] = cenario.registrar(_pedido(prioridade=Prioridade.ALTA))
    cenario.mudar().executar(item_id=registro.item.item_id, andamento=Andamento.EM_ESTUDO)
    cenario.descartar(registro.item.item_id)

    cenario.restaurar(registro.item.item_id)

    [item] = cenario.consultar().executar().itens
    assert (item.andamento, item.prioridade) == (Andamento.EM_ESTUDO, Prioridade.ALTA)
    assert (item.descartado_em, cenario.descartados()) == (None, [])


@pytest.mark.parametrize(
    "de_novo",
    [
        _pedido(),
        _pedido("idempotencia"),
        _pedido(aprofundar=True),
        _pedido(area="Arquitetura"),
        _pedido(area="Arquitetura", confirmo_que_e_diferente=True),
    ],
    ids=["igual", "sem_acento", "aprofundando", "outra_area", "insistindo"],
)
def test_registrar_o_que_foi_descartado_nao_cria_nem_reabre(
    de_novo: PedidoDeAprendizado,
) -> None:
    cenario = Cenario()
    [primeiro] = cenario.registrar(_pedido())
    cenario.descartar(primeiro.item.item_id)

    [registro] = cenario.registrar(de_novo)

    assert registro.desfecho is Desfecho.DESCARTADO
    assert registro.item.item_id == primeiro.item.item_id
    assert registro.item.aprofundamento is None
    assert (cenario.nomes(), cenario.descartados()) == ([], ["Idempotência"])


def test_nome_so_parecido_com_o_descartado_continua_pedindo_confirmacao() -> None:
    cenario = Cenario()
    [primeiro] = cenario.registrar(_pedido())
    cenario.descartar(primeiro.item.item_id)

    [sem_confirmar] = cenario.registrar(_pedido("Idempotência em APIs"))
    [confirmando] = cenario.registrar(
        _pedido("Idempotência em APIs", confirmo_que_e_diferente=True)
    )

    assert sem_confirmar.desfecho is Desfecho.PARECIDO
    assert sem_confirmar.item.descartado_em == MEIO_DIA
    assert confirmando.desfecho is Desfecho.CRIADO
    assert cenario.nomes() == ["Idempotência em APIs"]


@pytest.mark.parametrize("acao", ["descartar", "restaurar"])
def test_descartar_ou_restaurar_o_que_nao_existe(acao: str) -> None:
    with pytest.raises(ItemDaFilaNaoEncontrado):
        getattr(Cenario(), acao)(ItemId(UUID(int=404)))
