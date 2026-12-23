"""Identificadores publicados pelo Currículo (ADR 0005)."""

from __future__ import annotations

from typing import NewType
from uuid import UUID

CursoId = NewType("CursoId", UUID)
ModuloId = NewType("ModuloId", UUID)
MaterialId = NewType("MaterialId", UUID)
