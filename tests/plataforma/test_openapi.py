"""O esquema OpenAPI versionado precisa acompanhar a API: o front gera os tipos dele (ADR 0017)."""

from __future__ import annotations

import json
from pathlib import Path

from estudos.plataforma.api import esquema_openapi_em_texto

ARQUIVO = Path(__file__).resolve().parents[2] / "docs" / "api" / "openapi.json"


def test_o_arquivo_versionado_e_o_esquema_atual_da_api() -> None:
    assert ARQUIVO.is_file(), "Gere o esquema: uv run python scripts/exportar_openapi.py"

    versionado = ARQUIVO.read_text(encoding="utf-8")

    assert versionado == esquema_openapi_em_texto(), (
        "A API mudou e docs/api/openapi.json não. Regere: uv run python scripts/exportar_openapi.py"
    )


def test_as_operacoes_tem_o_nome_da_funcao_e_o_esquema_cobre_as_rotas_da_f1() -> None:
    esquema = json.loads(esquema_openapi_em_texto())

    operacoes = {
        operacao["operationId"]
        for caminho in esquema["paths"].values()
        for operacao in caminho.values()
    }

    assert operacoes == {
        "verificar_saude",
        "iniciar_sessao",
        "responder_card",
        "listar_cards",
        "aprovar_card",
        "descartar_card",
        "propor_cards",
        "propor_conceito",
        "listar_conceitos",
        "aprovar_conceito",
        "descartar_conceito",
        # Tela de aprovação (ADR 0024 e ADR 0025)
        "editar_conceito",
        "editar_card",
        "listar_propostas",
        "propor_conceito_com_cards",
        "aprovar_conceito_com_cards",
        # O que já foi aprovado (ADR 0031)
        "suspender_card",
        "reativar_card",
        "corrigir_card",
        "suspender_conceito",
        "reativar_conceito",
        "listar_suspensos",
        # Aprovação automática (ADR 0042)
        "consultar_automacao",
        "mudar_automacao",
        "aprovar_tudo",
        "desfazer_lote",
        # Currículo (ADR 0061)
        "listar_cursos",
        "criar_curso",
        "editar_curso",
        "remover_curso",
        "restaurar_curso",
        "dias_do_painel",
        "adicionar_modulo",
        "renomear_modulo",
        "remover_modulo",
        "restaurar_modulo",
        "adicionar_material",
        "editar_material",
        "remover_material",
        "restaurar_material",
        "ligar_conceitos",
        # Pré-requisitos (ADR 0062)
        "consultar_prerequisitos",
        "ligar_prerequisito",
        "tirar_prerequisito",
        "consultar_evidencia",
        "consultar_prerequisitos_com_dificuldade",
        "mudar_foco_do_curso",
        # Espaços (ADR 0064)
        "listar_espacos",
        "criar_espaco",
        "renomear_espaco",
        "ordenar_espacos",
        "tirar_espaco",
        "mover_area",
        "consultar_revisao_dos_espacos",
        "mudar_meta_do_espaco",
        # Foco (ADR 0059)
        "consultar_foco",
        "mudar_foco",
        # Arquivo (ADR 0045)
        "consultar_arquivo",
        "arquivar",
        "trazer_de_volta",
        # Conferência por um segundo modelo (ADR 0046)
        "listar_para_conferir",
        "dar_parecer",
        # Fila de aprendizado (ADR 0047)
        "consultar_fila_de_aprendizado",
        "mudar_item_da_fila",
        "descartar_item_da_fila",
        "restaurar_item_da_fila",
        # Página do conceito (ADR 0030)
        "listar_cards_do_conceito",
        "contar_cards_por_conceito",
        # Progresso (ADR 0049)
        "consultar_progresso",
        "consultar_retrospectiva",
        # Desfazer a última resposta (ADR 0032)
        "desfazer_resposta",
        # Diário de dúvidas (ADR 0053)
        "consultar_duvidas",
        "anotar_duvida",
        "resolver_duvida",
        "reabrir_duvida",
        "descartar_duvida",
        "restaurar_duvida",
        # Caderno de erros (ADR 0054)
        "consultar_tentativas",
        "confirmar_tentativas",
        "corrigir_tentativa",
        "descartar_tentativa",
        "restaurar_tentativa",
        "consultar_erros",
        # Lembrete de revisão (ADR 0055)
        "consultar_lembrete",
        "mudar_hora_do_lembrete",
        "ligar_lembrete",
        "desligar_lembrete",
        "mandar_aviso_de_teste",
        "enviar_lembrete",
    }


def test_as_notas_do_esquema_sao_as_quatro_da_adr_0018() -> None:
    esquema = json.loads(esquema_openapi_em_texto())

    assert esquema["components"]["schemas"]["Nota"]["enum"] == ["errei", "dificil", "bom", "facil"]
