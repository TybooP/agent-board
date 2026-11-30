#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"

: "${ALLOWED_DOMAIN:?Set ALLOWED_DOMAIN to your Google Workspace domain, for example ALLOWED_DOMAIN=example.com}"
NOTIFIER="${NOTIFIER:-slack}"
SLACK_MIRROR_CHANNEL="${SLACK_MIRROR_CHANNEL:-}"
if [ "${NOTIFIER}" = "slack" ] && [ -z "${SLACK_MIRROR_CHANNEL}" ]; then
  echo "Set SLACK_MIRROR_CHANNEL to the Slack channel ID for the board, or use NOTIFIER=log" >&2
  exit 1
fi

IMAGE="${REPOSITORY}/server:$(git rev-parse --short HEAD)"
gcloud builds submit --project "${PROJECT}" --region "${REGION}" \
  --config server/cloudbuild.yaml --substitutions "_IMAGE=${IMAGE}" .

SERVICE_URL="$(gcloud run services describe "${SERVICE}" --project "${PROJECT}" \
  --region "${REGION}" --format 'value(status.url)' 2>/dev/null || true)"

board_secrets=(agent-board-db-password agent-board-github-token)
if [ "${NOTIFIER}" = "slack" ]; then
  board_secrets+=(agent-board-slack-bot-token agent-board-slack-signing-secret)
fi
for secret in "${board_secrets[@]}"; do
  gcloud secrets add-iam-policy-binding "${secret}" --project "${PROJECT}" \
    --member "serviceAccount:${RUN_ACCOUNT}" \
    --role roles/secretmanager.secretAccessor >/dev/null
done
gcloud secrets add-iam-policy-binding "${ANTHROPIC_SECRET_NAME}" \
  --project "${ANTHROPIC_SECRET_PROJECT}" \
  --member "serviceAccount:${RUN_ACCOUNT}" \
  --role roles/secretmanager.secretAccessor >/dev/null
ANTHROPIC_SECRET_NUMBER="$(gcloud projects describe \
  "${ANTHROPIC_SECRET_PROJECT}" --format 'value(projectNumber)')"

secrets="DB_PASSWORD=agent-board-db-password:latest"
secrets+=",ANTHROPIC_API_KEY=projects/${ANTHROPIC_SECRET_NUMBER}/secrets/${ANTHROPIC_SECRET_NAME}:latest"
secrets+=",GITHUB_TOKEN=agent-board-github-token:latest"
if [ "${NOTIFIER}" = "slack" ]; then
  secrets+=",SLACK_BOT_TOKEN=agent-board-slack-bot-token:latest"
  secrets+=",SLACK_SIGNING_SECRET=agent-board-slack-signing-secret:latest"
fi

env_vars="ENVIRONMENT=production,ALLOWED_DOMAIN=${ALLOWED_DOMAIN}"
env_vars+=",DB_HOST=/cloudsql/${CONNECTION},DB_NAME=${DB_NAME},DB_USER=${DB_USER}"
env_vars+=",DISPATCH_MODE=cloud_tasks,TASKS_QUEUE=${QUEUE}"
env_vars+=",TASKS_SERVICE_ACCOUNT=${TASKS_ACCOUNT},SERVICE_URL=${SERVICE_URL}"
env_vars+=",NOTIFIER=${NOTIFIER},SLACK_MIRROR_CHANNEL=${SLACK_MIRROR_CHANNEL}"

gcloud run deploy "${SERVICE}" --project "${PROJECT}" --region "${REGION}" \
  --image "${IMAGE}" --service-account "${RUN_ACCOUNT}" \
  --no-invoker-iam-check --add-cloudsql-instances "${CONNECTION}" \
  --timeout 900 --memory 2Gi --cpu 2 --concurrency 10 \
  --min-instances 0 --max-instances 3 \
  --set-env-vars "${env_vars}" --set-secrets "${secrets}"

if [ -z "${SERVICE_URL}" ]; then
  SERVICE_URL="$(gcloud run services describe "${SERVICE}" \
    --project "${PROJECT}" --region "${REGION}" --format 'value(status.url)')"
  gcloud run services update "${SERVICE}" --project "${PROJECT}" \
    --region "${REGION}" --update-env-vars "SERVICE_URL=${SERVICE_URL}"
fi

echo "The board runs at ${SERVICE_URL}"
echo "Next: make set-board-url URL=${SERVICE_URL}, then commit and push"
