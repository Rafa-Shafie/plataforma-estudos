"""Função do Google que desliga o faturamento do projeto do Sabiá (ADR 0065, item 16).

Recebe pelo Pub/Sub os avisos do orçamento. `PROJETO` diz qual projeto desligar;
`CORTE_SIMULADO=sim` só escreve no registro o que faria.
"""

from __future__ import annotations

import base64
import json
import logging
import os

import functions_framework
from cloudevents.http import CloudEvent
from decisao import tratar
from google.cloud import billing_v1


def _desligar() -> None:
    billing_v1.CloudBillingClient().update_project_billing_info(
        name=f"projects/{os.environ['PROJETO']}",
        project_billing_info=billing_v1.ProjectBillingInfo(billing_account_name=""),
    )


@functions_framework.cloud_event
def cortar(evento: CloudEvent) -> None:
    aviso = json.loads(base64.b64decode(evento.data["message"]["data"]))
    resultado = tratar(
        aviso, desligar=_desligar, simulado=os.environ.get("CORTE_SIMULADO") == "sim"
    )
    logging.warning(
        "orçamento: gasto %s de %s: %s",
        aviso.get("costAmount"),
        aviso.get("budgetAmount"),
        resultado,
    )
