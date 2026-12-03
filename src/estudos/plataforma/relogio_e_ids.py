"""Implementações de produção das portas Relogio e GeradorDeIds (ADR 0004).

O núcleo nunca chama `datetime.now()` nem `uuid4()`: só a raiz de composição conhece o
relógio do sistema e o acaso. Os testes injetam um relógio fixo e ids previsíveis.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4


class RelogioDoSistema:
    """Cumpre a porta Relogio. Devolve o instante atual, em UTC."""

    def agora(self) -> datetime:
        return datetime.now(UTC)


class GeradorDeIdsAleatorios:
    """Cumpre a porta GeradorDeIds com UUIDs aleatórios."""

    def novo(self) -> UUID:
        return uuid4()
