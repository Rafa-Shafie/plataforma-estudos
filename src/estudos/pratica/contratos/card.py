"""Identificadores publicados por Prática."""

from __future__ import annotations

from typing import NewType
from uuid import UUID

CardId = NewType("CardId", UUID)
RevisaoId = NewType("RevisaoId", UUID)
