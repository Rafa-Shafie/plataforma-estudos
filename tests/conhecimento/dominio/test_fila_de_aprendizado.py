"""A fila de aprendizado (ADR 0047): o item, a repetição, a ordem e o que não se guarda."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from estudos.compartilhado.instante import InstanteSemFuso
from estudos.conhecimento.dominio.erros import DadoPessoalNaFila, ItemDaFilaInvalido
from estudos.conhecimento.dominio.fila_de_aprendizado import (
    Andamento,
    ItemDaFila,
    ItemId,
    Origem,
    Prioridade,
    TipoDeOrigem,
    ordem_na_fila,
    parecido_na_fila,
)

AGORA = datetime(2026, 12, 2, 12, 0, tzinfo=timezone(timedelta(hours=-3)))


def _item(
    nome: str = "Idempotência",
    area: str = "Sistemas Distribuídos",
    *,
    numero: int = 1,
    prioridade: Prioridade = Prioridade.MEDIA,
    andamento: Andamento = Andamento.PENDENTE,
    contexto: str = "O webhook do projeto pode chegar duas vezes.",
    origem: Origem | None = None,
    registrado_em: datetime = AGORA,
) -> ItemDaFila:
    return ItemDaFila(
        id=ItemId(UUID(int=numero)),
        nome=nome,
        area=area,
        prioridade=prioridade,
        origem=origem or Origem(TipoDeOrigem.PROJETO, "automações"),
        contexto=contexto,
        registrado_em=registrado_em,
        andamento=andamento,
    )


def test_o_item_nasce_pendente_e_apara_os_textos() -> None:
    item = ItemDaFila.registrar(
        id=ItemId(UUID(int=1)),
        nome="  Webhooks ",
        area=" Integração de Sistemas ",
        prioridade=Prioridade.ALTA,
        origem=Origem(TipoDeOrigem.CURSO, "  "),
        contexto="  Receber eventos sem perguntar toda hora.  ",
        agora=AGORA,
    )

    assert (item.nome, item.area) == ("Webhooks", "Integração de Sistemas")
    assert item.contexto == "Receber eventos sem perguntar toda hora."
    assert item.origem == Origem(TipoDeOrigem.CURSO, None)
    assert (item.andamento, item.aprofundamento, item.registrado_em) == (
        Andamento.PENDENTE,
        None,
        AGORA,
    )


def test_o_instante_do_registro_precisa_de_fuso() -> None:
    with pytest.raises(InstanteSemFuso):
        _item(registrado_em=datetime(2026, 12, 2, 12, 0))


@pytest.mark.parametrize(
    ("nome", "area", "contexto"),
    [
        ("   ", "Árvores", "motivo"),
        ("n" * 201, "Árvores", "motivo"),
        ("Heap", "", "motivo"),
        ("Heap", "a" * 121, "motivo"),
        ("Heap", "Árvores", " "),
        ("Heap", "Árvores", "c" * 501),
    ],
)
def test_texto_vazio_ou_longo_demais_e_recusado(nome: str, area: str, contexto: str) -> None:
    with pytest.raises(ItemDaFilaInvalido):
        _item(nome, area, contexto=contexto)


@pytest.mark.parametrize(
    "texto",
    [
        "Perguntar para fulano@empresa.com.br como funciona.",
        "O cadastro do CPF 123.456.789-09 falhou.",
        "Ligar no (11) 98765-4321 e ver o erro.",
        "Cartão 4111 1111 1111 1111 recusado.",
        "CNPJ 12.345.678/0001-90 duplicado.",
    ],
)
def test_dado_pessoal_obvio_e_recusado(texto: str) -> None:
    with pytest.raises(DadoPessoalNaFila):
        _item(contexto=texto)
    with pytest.raises(DadoPessoalNaFila):
        _item(origem=Origem(TipoDeOrigem.PROJETO, texto[:100]))


@pytest.mark.parametrize(
    "texto",
    [
        "A RFC 9110 define os códigos 200, 201 e 503.",
        "Vi na aula de 2026-12-11 que 2^32 dá os endereços do IPv4.",
        "Latência de 150 ms em 10000 pedidos por segundo.",
    ],
)
def test_numero_tecnico_nao_e_dado_pessoal(texto: str) -> None:
    assert _item(contexto=texto).contexto == texto


@pytest.mark.parametrize(
    ("nome", "area"),
    [
        ("idempotencia", "sistemas distribuidos"),
        ("A Idempotência", "Sistemas Distribuídos"),
        ("Idempotências", "Sistemas Distribuídos"),
    ],
)
def test_o_mesmo_nome_na_mesma_area_e_o_mesmo_item(nome: str, area: str) -> None:
    assert _item().e_o_mesmo_assunto(_item(nome, area, numero=2))


def test_o_mesmo_nome_em_outra_area_nao_e_o_mesmo_item_mas_e_parecido() -> None:
    antigo = _item("Heap", "Estruturas de Dados")
    novo = _item("Heap", "Sistemas Operacionais", numero=2)

    assert not antigo.e_o_mesmo_assunto(novo)
    assert parecido_na_fila(novo, [antigo]) is antigo


@pytest.mark.parametrize(
    ("antigo", "novo"),
    [
        ("Idempotência", "Idempotência em APIs"),
        ("Testes ponta a ponta (E2E)", "Testes E2E"),
        ("Armazenamento chave-valor (KV)", "Armazenamento chave-valor"),
    ],
)
def test_nome_parecido_e_apontado(antigo: str, novo: str) -> None:
    item = _item(antigo)

    assert not item.e_o_mesmo_assunto(_item(novo, numero=2))
    assert parecido_na_fila(_item(novo, numero=2), [item]) is item


@pytest.mark.parametrize(
    ("antigo", "novo"),
    [
        ("Consistência eventual", "Consistência forte"),
        ("Métodos HTTP", "Códigos de status HTTP"),
        ("Webhooks", "Idempotência"),
    ],
)
def test_assuntos_diferentes_nao_se_confundem(antigo: str, novo: str) -> None:
    assert parecido_na_fila(_item(novo, numero=2), [_item(antigo)]) is None


def test_aprofundar_reabre_o_estudado_e_guarda_o_motivo_sem_trocar_o_original() -> None:
    item = _item(andamento=Andamento.ESTUDADO, prioridade=Prioridade.BAIXA)

    reabriu = item.aprofundar("Agora preciso de chave de idempotência na API.")

    assert reabriu
    assert item.andamento is Andamento.PENDENTE
    assert item.prioridade is Prioridade.BAIXA
    assert item.aprofundamento == "Agora preciso de chave de idempotência na API."
    assert item.contexto == "O webhook do projeto pode chegar duas vezes."


@pytest.mark.parametrize("andamento", [Andamento.PENDENTE, Andamento.EM_ESTUDO])
def test_aprofundar_o_que_esta_aberto_so_guarda_o_motivo(andamento: Andamento) -> None:
    item = _item(andamento=andamento)

    assert not item.aprofundar("Falta o caso de concorrência.")
    assert item.andamento is andamento


def test_o_motivo_de_aprofundar_segue_as_mesmas_regras() -> None:
    with pytest.raises(DadoPessoalNaFila):
        _item().aprofundar("Falar com fulano@empresa.com")


def test_o_rafael_muda_a_prioridade_e_o_andamento() -> None:
    item = _item()

    item.priorizar(Prioridade.ALTA)
    item.mudar_andamento(Andamento.ADIADO)

    assert (item.prioridade, item.andamento) == (Prioridade.ALTA, Andamento.ADIADO)


def test_a_ordem_e_andamento_depois_prioridade_depois_o_mais_antigo() -> None:
    ontem = AGORA - timedelta(days=1)
    itens = [
        _item("e", numero=1, andamento=Andamento.ESTUDADO, prioridade=Prioridade.ALTA),
        _item("d", numero=2, andamento=Andamento.ADIADO, prioridade=Prioridade.ALTA),
        _item("c", numero=3, prioridade=Prioridade.BAIXA, registrado_em=ontem),
        _item("b2", numero=4, prioridade=Prioridade.ALTA),
        _item("b1", numero=5, prioridade=Prioridade.ALTA, registrado_em=ontem),
        _item("a", numero=6, andamento=Andamento.EM_ESTUDO, prioridade=Prioridade.BAIXA),
    ]

    assert [i.nome for i in sorted(itens, key=ordem_na_fila)] == ["a", "b1", "b2", "c", "d", "e"]


def test_descartar_guarda_a_primeira_data_e_restaurar_devolve_como_estava() -> None:
    item = _item(andamento=Andamento.EM_ESTUDO, prioridade=Prioridade.ALTA)

    item.descartar(AGORA)
    item.descartar(AGORA + timedelta(days=1))

    assert (item.descartado, item.descartado_em) == (True, AGORA)

    item.restaurar()

    assert (item.descartado, item.descartado_em) == (False, None)
    assert (item.andamento, item.prioridade) == (Andamento.EM_ESTUDO, Prioridade.ALTA)


def test_o_descarte_exige_data_com_fuso() -> None:
    with pytest.raises(InstanteSemFuso):
        _item().descartar(datetime(2026, 12, 2, 12, 0))
