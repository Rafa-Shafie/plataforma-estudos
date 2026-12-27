"""Tabelas de Prática no Postgres, no esquema `pratica` (ADR 0022).

Sem chave estrangeira para outros contextos: o conceito do card mora em `conhecimento`, e
cada contexto cuida do próprio esquema (ADR 0005). A coerência é garantida pelos casos de uso.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Text,
    false,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ESQUEMA = "pratica"


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


class CardRegistro(Base):
    """Uma linha da tabela `card`. A agenda vai em três colunas, todas nulas ou todas cheias."""

    __tablename__ = "card"
    __table_args__ = (
        CheckConstraint(
            "situacao in ('proposto', 'ativo', 'descartado', 'suspenso')", name="ck_card_situacao"
        ),
        CheckConstraint(
            "(agenda_vence_em is null) = (agenda_por_dia is null)"
            " and (agenda_vence_em is null) = (agenda_dados is null)",
            name="ck_card_agenda_completa",
        ),
        CheckConstraint(
            "aprovado_por in ('rafael', 'lote', 'politica', 'conferencia')",
            name="ck_card_aprovado_por",
        ),
        CheckConstraint(
            "(parecer_em is null) = (parecer_veredito is null)"
            " and (parecer_em is null) = (parecer_motivo is null)"
            " and (parecer_em is null) = (parecer_modelo is null)",
            name="ck_card_parecer_completo",
        ),
        CheckConstraint(
            "(aprovado_em is null) = (aprovado_por is null)", name="ck_card_aprovacao_completa"
        ),
        Index("ix_card_conceito", "conceito_id"),
        Index("ix_card_situacao_vencimento", "situacao", "agenda_vence_em"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    conceito_id: Mapped[UUID]
    tipo: Mapped[str] = mapped_column(String(40))
    conteudo: Mapped[dict[str, Any]] = mapped_column(JSONB)
    origem: Mapped[str] = mapped_column(String(20))
    situacao: Mapped[str] = mapped_column(String(20))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    agenda_vence_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    agenda_por_dia: Mapped[bool | None] = mapped_column(Boolean)
    agenda_dados: Mapped[str | None] = mapped_column(Text)
    aprovado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    aprovado_por: Mapped[str | None] = mapped_column(String(20))
    versao_da_politica: Mapped[int | None]
    retido_por: Mapped[str | None] = mapped_column(Text)
    arquivado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    aguarda_conferencia: Mapped[bool] = mapped_column(Boolean, server_default=false())
    parecer_veredito: Mapped[str | None] = mapped_column(String(20))
    parecer_motivo: Mapped[str | None] = mapped_column(Text)
    parecer_modelo: Mapped[str | None] = mapped_column(String(100))
    parecer_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modelo_declarado: Mapped[str | None] = mapped_column(String(100))


class PoliticaRegistro(Base):
    """Os interruptores da aprovação automática: uma linha só (ADR 0042 e 0046)."""

    __tablename__ = "politica_de_aprovacao"
    __table_args__ = (CheckConstraint("id = 1", name="ck_politica_uma_so"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    ligada: Mapped[bool] = mapped_column(Boolean)
    mudada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    conferencia: Mapped[bool] = mapped_column(Boolean, server_default=false())


class CardVersaoRegistro(Base):
    """O que um card dizia antes de uma correção. Só acrescenta (ADR 0031)."""

    __tablename__ = "card_versao"
    __table_args__ = (Index("ix_card_versao_card", "card_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    card_id: Mapped[UUID] = mapped_column(ForeignKey(f"{ESQUEMA}.card.id"))
    tipo: Mapped[str] = mapped_column(String(40))
    conteudo: Mapped[dict[str, Any]] = mapped_column(JSONB)
    substituida_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RevisaoRegistro(Base):
    """Uma linha da tabela `revisao`: histórico permanente, nunca alterado nem apagado."""

    __tablename__ = "revisao"
    __table_args__ = (
        CheckConstraint("nota in ('errei', 'dificil', 'bom', 'facil')", name="ck_revisao_nota"),
        CheckConstraint(
            "confianca is null or confianca in ('chutando', 'talvez', 'seguro', 'certeza')",
            name="ck_revisao_confianca",
        ),
        CheckConstraint(
            "(agenda_anterior_vence_em is null) = (agenda_anterior_por_dia is null)"
            " and (agenda_anterior_vence_em is null) = (agenda_anterior_dados is null)",
            name="ck_revisao_agenda_anterior_completa",
        ),
        CheckConstraint(
            "agenda_anterior_vence_em is null or agenda_anterior_guardada",
            name="ck_revisao_agenda_anterior_guardada",
        ),
        Index("ix_revisao_dia_de_estudo", "dia_de_estudo"),
        Index("ix_revisao_card", "card_id", "revisada_em"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    card_id: Mapped[UUID]
    conceito_id: Mapped[UUID]
    nota: Mapped[str] = mapped_column(String(20))
    revisada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    dia_de_estudo: Mapped[date] = mapped_column(Date)
    era_nova: Mapped[bool] = mapped_column(Boolean)
    confianca: Mapped[str | None] = mapped_column(String(10), nullable=True)
    agenda_anterior_guardada: Mapped[bool] = mapped_column(Boolean, server_default=false())
    """Falso nas revisões de antes do desfazer (ADR 0032): elas não se desfazem."""
    agenda_anterior_vence_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    agenda_anterior_por_dia: Mapped[bool | None] = mapped_column(Boolean)
    agenda_anterior_dados: Mapped[str | None] = mapped_column(Text)
    anulada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    aquecimento: Mapped[bool] = mapped_column(Boolean, server_default=false())


class DuvidaRegistro(Base):
    """Uma linha do diário de dúvidas (ADR 0053)."""

    __tablename__ = "duvida"
    __table_args__ = (
        CheckConstraint(
            "origem in ('projeto', 'curso', 'livro', 'artigo', 'conversa', 'outro')",
            name="ck_duvida_origem",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    pergunta: Mapped[str] = mapped_column(String(500))
    origem: Mapped[str] = mapped_column(String(10))
    origem_detalhe: Mapped[str | None] = mapped_column(String(120))
    conceito_id: Mapped[UUID | None]
    registrada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolvida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    entendimento: Mapped[str | None] = mapped_column(String(500))
    descartada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TentativaRegistro(Base):
    """Uma linha do caderno de erros (ADR 0054). Sem enunciado."""

    __tablename__ = "tentativa"
    __table_args__ = (
        CheckConstraint(
            "fonte in ('fixacao', 'lista', 'simulado', 'prova')", name="ck_tentativa_fonte"
        ),
        CheckConstraint(
            "tipo_de_erro is null or (not acertou and tipo_de_erro in"
            " ('lacuna', 'confusao', 'aplicacao', 'interpretacao', 'descuido'))",
            name="ck_tentativa_tipo_de_erro",
        ),
        CheckConstraint(
            "confianca is null or confianca in ('chutando', 'talvez', 'seguro', 'certeza')",
            name="ck_tentativa_confianca",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    fonte: Mapped[str] = mapped_column(String(10))
    atividade: Mapped[str] = mapped_column(String(120))
    questao: Mapped[int]
    feita_em: Mapped[date] = mapped_column(Date)
    conceito_id: Mapped[UUID]
    acertou: Mapped[bool] = mapped_column(Boolean)
    tipo_de_erro: Mapped[str | None] = mapped_column(String(15))
    confianca: Mapped[str | None] = mapped_column(String(10))
    registrada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    confirmada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    descartada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LembreteRegistro(Base):
    """A configuração do lembrete (ADR 0055): uma linha só."""

    __tablename__ = "lembrete"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_lembrete_linha_unica"),
        CheckConstraint("hora between 0 and 23", name="ck_lembrete_hora"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    hora: Mapped[int]
    ultimo_dia: Mapped[date | None] = mapped_column(Date)


class AreaEmFocoRegistro(Base):
    """Uma área em foco (ADR 0059). Sem linhas, não há foco."""

    __tablename__ = "area_em_foco"

    area: Mapped[str] = mapped_column(Text, primary_key=True)


class CursoEmFocoRegistro(Base):
    """Um curso em foco (ADR 0061). O curso é de outro esquema: sem chave estrangeira."""

    __tablename__ = "curso_em_foco"

    curso_id: Mapped[UUID] = mapped_column(primary_key=True)


class MetaDoEspacoRegistro(Base):
    """A meta de novos de um espaço (ADR 0064). O espaço é de outro esquema: sem chave."""

    __tablename__ = "meta_do_espaco"
    __table_args__ = (CheckConstraint("meta between 0 and 100", name="ck_meta_do_espaco"),)

    espaco_id: Mapped[UUID] = mapped_column(primary_key=True)
    meta: Mapped[int]


class InscricaoDeAvisoRegistro(Base):
    """Um aparelho que recebe o lembrete. O endereço é secreto: não vai para registro."""

    __tablename__ = "inscricao_de_aviso"

    endereco: Mapped[str] = mapped_column(String(1000), primary_key=True)
    chave_publica: Mapped[str] = mapped_column(String(100))
    segredo: Mapped[str] = mapped_column(String(40))
    ligada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
