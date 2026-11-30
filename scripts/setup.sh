#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"

echo "Setting up the agent board in project ${PROJECT} (${REGION})"

gcloud services enable --project "${PROJECT}" \
  run.googleapis.com sqladmin.googleapis.com cloudtasks.googleapis.com \
  secretmanager.googleapis.com artifactregistry.googleapis.com \
  cloudbuild.googleapis.com

gcloud artifacts repositories describe agent-board --project "${PROJECT}" \
  --location "${REGION}" >/dev/null 2>&1 \
  || gcloud artifacts repositories create agent-board --project "${PROJECT}" \
    --location "${REGION}" --repository-format docker

for account in agent-board-run agent-board-tasks; do
  gcloud iam service-accounts describe \
    "${account}@${PROJECT}.iam.gserviceaccount.com" --project "${PROJECT}" \
    >/dev/null 2>&1 \
    || gcloud iam service-accounts create "${account}" --project "${PROJECT}"
done

gcloud projects add-iam-policy-binding "${PROJECT}" --condition None \
  --member "serviceAccount:${RUN_ACCOUNT}" --role roles/cloudsql.client \
  >/dev/null

gcloud iam service-accounts add-iam-policy-binding "${TASKS_ACCOUNT}" \
  --project "${PROJECT}" --member "serviceAccount:${RUN_ACCOUNT}" \
  --role roles/iam.serviceAccountUser >/dev/null

gcloud sql instances describe "${SQL_INSTANCE}" --project "${PROJECT}" \
  >/dev/null 2>&1 \
  || gcloud sql instances create "${SQL_INSTANCE}" --project "${PROJECT}" \
    --region "${REGION}" --database-version POSTGRES_16 \
    --edition enterprise --tier db-f1-micro --storage-size 10

gcloud sql databases describe "${DB_NAME}" --instance "${SQL_INSTANCE}" \
  --project "${PROJECT}" >/dev/null 2>&1 \
  || gcloud sql databases create "${DB_NAME}" --instance "${SQL_INSTANCE}" \
    --project "${PROJECT}"

if ! gcloud secrets describe agent-board-db-password --project "${PROJECT}" \
  >/dev/null 2>&1; then
  password="$(openssl rand -hex 24)"
  gcloud sql users create "${DB_USER}" --instance "${SQL_INSTANCE}" \
    --project "${PROJECT}" --password "${password}"
  printf '%s' "${password}" | gcloud secrets create agent-board-db-password \
    --project "${PROJECT}" --data-file -
fi

gcloud tasks queues describe "${QUEUE_NAME}" --project "${PROJECT}" \
  --location "${REGION}" >/dev/null 2>&1 \
  || gcloud tasks queues create "${QUEUE_NAME}" --project "${PROJECT}" \
    --location "${REGION}" --max-concurrent-dispatches 5 --max-attempts 3 \
    --min-backoff 30s --max-backoff 600s

gcloud tasks queues add-iam-policy-binding "${QUEUE_NAME}" \
  --project "${PROJECT}" --location "${REGION}" \
  --member "serviceAccount:${RUN_ACCOUNT}" --role roles/cloudtasks.enqueuer \
  >/dev/null

echo "Done. Next: make secrets PROJECT=${PROJECT}"
