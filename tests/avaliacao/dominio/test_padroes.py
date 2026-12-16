"""O padrão de erro: o mesmo tipo em 3 conceitos nos últimos 90 dias (ADR 0054)."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from estudos.avaliacao.dominio.padroes import Resultado, na_janela, padroes
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro

HOJE = date(2026, 12, 10)


def _erro(
    numero: int,
    conceito: int,
    tipo: TipoDeErro | None = TipoDeErro.CONFUSAO,
    *,
    dias_atras: int = 0,
) -> Resultado:
    return Resultado(
        posicao=numero,
        tentativa_id=TentativaId(UUID(int=numero)),
        conceito_id=ConceitoId(UUID(int=conceito)),
        fonte=Fonte.LISTA,
        acertou=False,
        tipo_de_erro=tipo,
        confianca=None,
        feita_em=HOJE - timedelta(days=dias_atras),
    )


def test_tres_conceitos_diferentes_formam_um_padrao() -> None:
    [padrao] = padroes([_erro(1, 1), _erro(2, 2), _erro(3, 3), _erro(4, 3)], HOJE)

    assert padrao.tipo is TipoDeErro.CONFUSAO
    assert (len(padrao.conceito_ids), padrao.erros) == (3, 4)


def test_muitos_erros_em_dois_conceitos_nao_sao_padrao() -> None:
    assert padroes([_erro(n, n % 2) for n in range(8)], HOJE) == []


def test_tipos_diferentes_nao_se_somam_e_sem_tipo_nao_conta() -> None:
    resultados = [
        _erro(1, 1),
        _erro(2, 2),
        _erro(3, 3, TipoDeErro.LACUNA),
        _erro(4, 4, None),
        _erro(5, 5, None),
        _erro(6, 6, None),
    ]

    assert padroes(resultados, HOJE) == []


def test_a_janela_sao_90_dias_contando_hoje() -> None:
    dentro = _erro(1, 1, dias_atras=89)
    fora = _erro(2, 2, dias_atras=90)

    assert na_janela([dentro, fora], HOJE) == [dentro]
    assert padroes([_erro(3, 3), _erro(4, 4), fora], HOJE) == []


def test_o_padrao_que_pega_mais_conceitos_vem_antes() -> None:
    resultados = [_erro(n, n, TipoDeErro.LACUNA) for n in range(3)]
    resultados += [_erro(n, n, TipoDeErro.DESCUIDO) for n in range(10, 14)]

    assert [p.tipo for p in padroes(resultados, HOJE)] == [
        TipoDeErro.DESCUIDO,
        TipoDeErro.LACUNA,
    ]
