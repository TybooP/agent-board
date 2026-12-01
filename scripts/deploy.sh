#!/usr/bin/env bash
set -euo pipefail

: "${PROJECT:?Set PROJECT to the GCP project for the board}"
: "${ALLOWED_DOMAIN:?Set ALLOWED_DOMAIN to your Google Workspace domain}"
REGION="${REGION:-europe-west2}"
NOTIFIER="${NOTIFIER:-slack}"
SLACK_MIRROR_CHANNEL="${SLACK_MIRROR_CHANNEL:-}"
PLUGIN_OAUTH_CLIENT_ID="${PLUGIN_OAUTH_CLIENT_ID:-}"
ANTHROPIC_SECRET="${ANTHROPIC_SECRET:-projects/${PROJECT}/secrets/agent-board-anthropic-api-key}"

NAME="agent-board"
DB_NAME="agent_board"
DB_USER="agent_board"
RUN_ACCOUNT="agent-board-run@${PROJECT}.iam.gserviceaccount.com"
TASKS_ACCOUNT="agent-board-tasks@${PROJECT}.iam.gserviceaccount.com"
QUEUE="projects/${PROJECT}/locations/${REGION}/queues/${NAME}"
CONNECTION="${PROJECT}:${REGION}:${NAME}"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/${NAME}/server:$(git rev-parse --short HEAD)"

if [[ ! "${ANTHROPIC_SECRET}" =~ ^projects/([^/]+)/secrets/([^/:]+)$ ]]; then
  echo "ANTHROPIC_SECRET must look like projects/<project>/secrets/<name>" >&2
  exit 1
fi
ANTHROPIC_PROJECT="${BASH_REMATCH[1]}"
ANTHROPIC_NAME="${BASH_REMATCH[2]}"

SECRETS=(agent-board-github-token)
if [ "${NOTIFIER}" = "slack" ]; then
  if [ -z "${SLACK_MIRROR_CHANNEL}" ]; then
    echo "Set SLACK_MIRROR_CHANNEL to the board's Slack channel ID, or use NOTIFIER=log" >&2
    exit 1
  fi
  SECRETS+=(agent-board-slack-bot-token agent-board-slack-signing-secret)
fi

check_secrets() {
  local missing=()
  for secret in "${SECRETS[@]}"; do
    gcloud secrets describe "${secret}" --project "${PROJECT}" >/dev/null 2>&1 \
      || missing+=("${secret}")
  done
  gcloud secrets describe "${ANTHROPIC_NAME}" --project "${ANTHROPIC_PROJECT}" \
    >/dev/null 2>&1 || missing+=("${ANTHROPIC_SECRET}")
  if [ "${#missing[@]}" -gt 0 ]; then
    echo "Create these secrets first (see the README): ${missing[*]}" >&2
    exit 1
  fi
}

create_infrastructure() {
  gcloud services enable --project "${PROJECT}" run.googleapis.com \
    sqladmin.googleapis.com cloudtasks.googleapis.com \
    secretmanager.googleapis.com artifactregistry.googleapis.com \
    cloudbuild.googleapis.com cloudscheduler.googleapis.com

  gcloud artifacts repositories describe "${NAME}" --project "${PROJECT}" \
    --location "${REGION}" >/dev/null 2>&1 \
    || gcloud artifacts repositories create "${NAME}" --project "${PROJECT}" \
      --location "${REGION}" --repository-format docker

  for account in agent-board-run agent-board-tasks; do
    gcloud iam service-accounts describe \
      "${account}@${PROJECT}.iam.gserviceaccount.com" \
      --project "${PROJECT}" >/dev/null 2>&1 \
      || gcloud iam service-accounts create "${account}" --project "${PROJECT}"
  done

  gcloud sql instances describe "${NAME}" --project "${PROJECT}" \
    >/dev/null 2>&1 \
    || gcloud sql instances create "${NAME}" --project "${PROJECT}" \
      --region "${REGION}" --database-version POSTGRES_16 \
      --edition enterprise --tier db-f1-micro --storage-size 10

  gcloud sql databases describe "${DB_NAME}" --instance "${NAME}" \
    --project "${PROJECT}" >/dev/null 2>&1 \
    || gcloud sql databases create "${DB_NAME}" --instance "${NAME}" \
      --project "${PROJECT}"

  if ! gcloud secrets describe agent-board-db-password --project "${PROJECT}" \
    >/dev/null 2>&1; then
    local password
    password="$(openssl rand -hex 24)"
    gcloud sql users create "${DB_USER}" --instance "${NAME}" \
      --project "${PROJECT}" --password "${password}"
    printf '%s' "${password}" | gcloud secrets create agent-board-db-password \
      --project "${PROJECT}" --data-file -
  fi

  if ! gcloud secrets describe agent-board-link-secret --project "${PROJECT}" \
    >/dev/null 2>&1; then
    openssl rand -hex 32 | tr -d '\n' | gcloud secrets create \
      agent-board-link-secret --project "${PROJECT}" --data-file -
  fi

  if ! gcloud secrets describe agent-board-key-secret --project "${PROJECT}" \
    >/dev/null 2>&1; then
    openssl rand -hex 32 | tr -d '\n' | gcloud secrets create \
      agent-board-key-secret --project "${PROJECT}" --data-file -
  fi

  gcloud tasks queues describe "${NAME}" --project "${PROJECT}" \
    --location "${REGION}" >/dev/null 2>&1 \
    || gcloud tasks queues create "${NAME}" --project "${PROJECT}" \
      --location "${REGION}" --max-concurrent-dispatches 5 --max-attempts 3 \
      --min-backoff 30s --max-backoff 600s
}

grant_access() {
  local member="serviceAccount:${RUN_ACCOUNT}"
  gcloud projects add-iam-policy-binding "${PROJECT}" --condition None \
    --member "${member}" --role roles/cloudsql.client >/dev/null
  gcloud tasks queues add-iam-policy-binding "${NAME}" --project "${PROJECT}" \
    --location "${REGION}" --member "${member}" \
    --role roles/cloudtasks.enqueuer >/dev/null
  gcloud iam service-accounts add-iam-policy-binding "${TASKS_ACCOUNT}" \
    --project "${PROJECT}" --member "${member}" \
    --role roles/iam.serviceAccountUser >/dev/null
  for secret in agent-board-db-password agent-board-link-secret \
    agent-board-key-secret "${SECRETS[@]}"; do
    gcloud secrets add-iam-policy-binding "${secret}" --project "${PROJECT}" \
      --member "${member}" --role roles/secretmanager.secretAccessor >/dev/null
  done
  gcloud secrets add-iam-policy-binding "${ANTHROPIC_NAME}" \
    --project "${ANTHROPIC_PROJECT}" --member "${member}" \
    --role roles/secretmanager.secretAccessor >/dev/null
}

service_url() {
  gcloud run services describe "${NAME}" --project "${PROJECT}" \
    --region "${REGION}" --format 'value(status.url)' 2>/dev/null || true
}

build_and_deploy() {
  gcloud builds submit --project "${PROJECT}" --region "${REGION}" \
    --config server/cloudbuild.yaml --substitutions "_IMAGE=${IMAGE}" .

  local url anthropic_number secrets env_vars
  url="$(service_url)"
  anthropic_number="$(gcloud projects describe "${ANTHROPIC_PROJECT}" \
    --format 'value(projectNumber)')"

  secrets="DB_PASSWORD=agent-board-db-password:latest"
  secrets+=",LINK_SECRET=agent-board-link-secret:latest"
  secrets+=",KEY_SECRET=agent-board-key-secret:latest"
  secrets+=",ANTHROPIC_API_KEY=projects/${anthropic_number}/secrets/${ANTHROPIC_NAME}:latest"
  secrets+=",GITHUB_TOKEN=agent-board-github-token:latest"
  if [ "${NOTIFIER}" = "slack" ]; then
    secrets+=",SLACK_BOT_TOKEN=agent-board-slack-bot-token:latest"
    secrets+=",SLACK_SIGNING_SECRET=agent-board-slack-signing-secret:latest"
  fi

  env_vars="ENVIRONMENT=production,ALLOWED_DOMAIN=${ALLOWED_DOMAIN}"
  env_vars+=",DB_HOST=/cloudsql/${CONNECTION},DB_NAME=${DB_NAME},DB_USER=${DB_USER}"
  env_vars+=",DISPATCH_MODE=cloud_tasks,TASKS_QUEUE=${QUEUE}"
  env_vars+=",TASKS_SERVICE_ACCOUNT=${TASKS_ACCOUNT},SERVICE_URL=${url}"
  env_vars+=",NOTIFIER=${NOTIFIER},SLACK_MIRROR_CHANNEL=${SLACK_MIRROR_CHANNEL}"
  env_vars+=",PLUGIN_OAUTH_CLIENT_ID=${PLUGIN_OAUTH_CLIENT_ID}"

  gcloud run deploy "${NAME}" --project "${PROJECT}" --region "${REGION}" \
    --image "${IMAGE}" --service-account "${RUN_ACCOUNT}" \
    --no-invoker-iam-check --add-cloudsql-instances "${CONNECTION}" \
    --timeout 900 --memory 2Gi --cpu 2 --concurrency 10 \
    --min-instances 0 --max-instances 3 \
    --set-env-vars "${env_vars}" --set-secrets "${secrets}"

  if [ -z "${url}" ]; then
    gcloud run services update "${NAME}" --project "${PROJECT}" \
      --region "${REGION}" --update-env-vars "SERVICE_URL=$(service_url)"
  fi
}

ensure_sweep_job() {
  local url action
  url="$(service_url)"
  action=create
  if gcloud scheduler jobs describe "${NAME}-sweep" --project "${PROJECT}" \
    --location "${REGION}" >/dev/null 2>&1; then
    action=update
  fi
  gcloud scheduler jobs "${action}" http "${NAME}-sweep" \
    --project "${PROJECT}" --location "${REGION}" \
    --schedule "*/10 * * * *" --uri "${url}/tasks/sweep" \
    --http-method POST --oidc-service-account-email "${TASKS_ACCOUNT}" \
    --oidc-token-audience "${url}" >/dev/null
}

write_board_url() {
  local url settings
  url="$(service_url)"
  settings="$(grep -rl '^DEPLOYED_BOARD_URL = ' plugin/src)"
  sed -i.bak "s|^DEPLOYED_BOARD_URL = .*|DEPLOYED_BOARD_URL = \"${url}\"|" \
    "${settings}"
  rm "${settings}.bak"
  echo "The board runs at ${url}"
  if ! git diff --quiet -- "${settings}"; then
    echo "The plugin now points at it. Commit and push ${settings}."
  fi
}

check_secrets
create_infrastructure
grant_access
build_and_deploy
ensure_sweep_job
write_board_url
