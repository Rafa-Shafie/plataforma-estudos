#!/usr/bin/env bash
# Monta o Google Cloud do Sabiá (ADR 0065). Roda no computador de quem hospeda, com o `gcloud`
# já conectado. Passo a passo e ordem: docs/nuvem.md. Nenhuma senha passa por aqui.
#
#   PROJETO=<id> bash nuvem/montar.sh base                      contas, cofre, imagens, GitHub
#   PROJETO=<id> CONTA_DE_FATURAMENTO=<id> bash nuvem/montar.sh corte    corte de gasto (ensaio)
#   PROJETO=<id> bash nuvem/montar.sh porta                     depois da primeira publicação
#   PROJETO=<id> bash nuvem/montar.sh rotinas                   só na virada
set -euo pipefail

: "${PROJETO:?defina PROJETO com o ID do projeto}"
REGIAO="southamerica-east1"
REPOSITORIO="Rafa-Shafie/plataforma-estudos"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"

g() { gcloud --project="$PROJETO" --quiet "$@"; }
email() { echo "$1@$PROJETO.iam.gserviceaccount.com"; }

conta() {
  g iam service-accounts describe "$(email "$1")" >/dev/null 2>&1 ||
    g iam service-accounts create "$1" --display-name="$2"
}

papel() { # conta, papel no projeto
  g projects add-iam-policy-binding "$PROJETO" \
    --member="serviceAccount:$(email "$1")" --role="$2" --condition=None >/dev/null
}

segredo() { # nome do segredo, conta que pode ler
  g secrets describe "$1" >/dev/null 2>&1 ||
    g secrets create "$1" --replication-policy=user-managed --locations="$REGIAO"
  g secrets add-iam-policy-binding "$1" \
    --member="serviceAccount:$(email "$2")" --role=roles/secretmanager.secretAccessor >/dev/null
}

base() {
  g services enable run.googleapis.com artifactregistry.googleapis.com \
    secretmanager.googleapis.com cloudscheduler.googleapis.com iam.googleapis.com \
    iamcredentials.googleapis.com sts.googleapis.com

  conta sabia-servidor "Sabia: servidor"
  conta sabia-copia "Sabia: copia diaria"
  conta sabia-porta "Sabia: Worker do Cloudflare"
  conta sabia-agenda "Sabia: agenda"
  conta sabia-publicar "Sabia: publicacao pelo GitHub"

  # A senha entra depois, por quem hospeda. O segredo da cópia só é criado na virada: até lá a
  # publicação de teste não tem como gravar no lugar das cópias verdadeiras.
  segredo sabia-servidor sabia-servidor

  g artifacts repositories describe sabia --location="$REGIAO" >/dev/null 2>&1 ||
    g artifacts repositories create sabia --repository-format=docker --location="$REGIAO"
  g artifacts repositories set-cleanup-policies sabia --location="$REGIAO" \
    --policy="$RAIZ/nuvem/limpeza.json" --no-dry-run
  g artifacts repositories add-iam-policy-binding sabia --location="$REGIAO" \
    --member="serviceAccount:$(email sabia-publicar)" --role=roles/artifactregistry.writer >/dev/null

  papel sabia-publicar roles/run.developer
  for usada in sabia-servidor sabia-copia; do
    g iam service-accounts add-iam-policy-binding "$(email "$usada")" \
      --member="serviceAccount:$(email sabia-publicar)" \
      --role=roles/iam.serviceAccountUser >/dev/null
  done

  # O GitHub entra sem chave guardada, e só o publicar.yml rodando na main.
  g iam workload-identity-pools describe github --location=global >/dev/null 2>&1 ||
    g iam workload-identity-pools create github --location=global
  g iam workload-identity-pools providers describe sabia --location=global \
    --workload-identity-pool=github >/dev/null 2>&1 ||
    g iam workload-identity-pools providers create-oidc sabia --location=global \
      --workload-identity-pool=github \
      --issuer-uri="https://token.actions.githubusercontent.com" \
      --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
      --attribute-condition="assertion.repository == '$REPOSITORIO' && assertion.workflow_ref == '$REPOSITORIO/.github/workflows/publicar.yml@refs/heads/main'"
  pool="$(g iam workload-identity-pools describe github --location=global --format='value(name)')"
  g iam service-accounts add-iam-policy-binding "$(email sabia-publicar)" \
    --member="principalSet://iam.googleapis.com/$pool/attribute.repository/$REPOSITORIO" \
    --role=roles/iam.workloadIdentityUser >/dev/null

  echo
  echo "Ponha em GitHub > Settings > Secrets and variables > Actions, como SECRETS:"
  echo "  GCP_PROJETO = $PROJETO"
  echo "  GCP_PROVEDOR = $(g iam workload-identity-pools providers describe sabia \
    --location=global --workload-identity-pool=github --format='value(name)')"
  echo "  GCP_CONTA_DE_PUBLICACAO = $(email sabia-publicar)"
}

corte() {
  : "${CONTA_DE_FATURAMENTO:?defina CONTA_DE_FATURAMENTO com o ID da conta de faturamento}"
  g services enable cloudfunctions.googleapis.com cloudbuild.googleapis.com run.googleapis.com \
    eventarc.googleapis.com pubsub.googleapis.com cloudbilling.googleapis.com \
    billingbudgets.googleapis.com
  conta sabia-corte "Sabia: corte de gasto"
  papel sabia-corte roles/billing.projectManager
  papel sabia-corte roles/run.invoker
  papel sabia-corte roles/eventarc.eventReceiver
  g pubsub topics describe sabia-gasto >/dev/null 2>&1 || g pubsub topics create sabia-gasto
  g functions deploy sabia-corte --gen2 --region="$REGIAO" --runtime=python313 \
    --source="$RAIZ/nuvem/corte" --entry-point=cortar --trigger-topic=sabia-gasto \
    --run-service-account="$(email sabia-corte)" \
    --trigger-service-account="$(email sabia-corte)" \
    --max-instances=1 --memory=256Mi \
    --set-env-vars="PROJETO=$PROJETO,CORTE_SIMULADO=${CORTE_SIMULADO:-sim}"
  echo
  echo "Ligue o orçamento ao tópico sabia-gasto (docs/nuvem.md) e faça o ensaio."
  echo "Para valer: repita com CORTE_SIMULADO=nao."
}

porta() {
  g run services add-iam-policy-binding sabia --region="$REGIAO" \
    --member="serviceAccount:$(email sabia-porta)" --role=roles/run.invoker >/dev/null
  echo "ORIGEM = $(g run services describe sabia --region="$REGIAO" --format='value(status.url)')"
  echo "Chave do Worker (crie, ponha no cofre do Worker e apague o arquivo):"
  echo "  gcloud iam service-accounts keys create porta.json --iam-account=$(email sabia-porta)"
}

rotinas() {
  : "${ROTINAS_URL:?defina ROTINAS_URL (https://...)}"
  : "${ARQUIVO_DAS_CREDENCIAIS:?arquivo com as linhas ID=... e SEGREDO=... das rotinas}"
  # shellcheck disable=SC1090
  . "$ARQUIVO_DAS_CREDENCIAIS"
  local cabecalhos="CF-Access-Client-Id=$ID,CF-Access-Client-Secret=$SEGREDO"
  g scheduler jobs create http sabia-lembrete --location="$REGIAO" \
    --schedule="0 * * * *" --time-zone="America/Sao_Paulo" \
    --uri="${ROTINAS_URL%/}/api/lembrete/enviar" --http-method=POST \
    --headers="$cabecalhos" --attempt-deadline=120s >/dev/null

  g run jobs add-iam-policy-binding sabia-copia --region="$REGIAO" \
    --member="serviceAccount:$(email sabia-agenda)" --role=roles/run.invoker >/dev/null
  g scheduler jobs create http sabia-copia --location="$REGIAO" \
    --schedule="7 12 * * *" --time-zone="America/Sao_Paulo" \
    --uri="https://run.googleapis.com/v2/projects/$PROJETO/locations/$REGIAO/jobs/sabia-copia:run" \
    --http-method=POST --oauth-service-account-email="$(email sabia-agenda)" >/dev/null
}

case "${1:-}" in
  base | corte | porta | rotinas) "$1" ;;
  *) echo "uso: montar.sh base | corte | porta | rotinas" >&2 && exit 2 ;;
esac
