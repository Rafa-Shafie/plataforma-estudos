"""O que a Ingestão publica sobre um despejo."""

from __future__ import annotations

from typing import NewType
from uuid import UUID

DespejoId = NewType("DespejoId", UUID)
