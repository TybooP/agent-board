set -euo pipefail

: "${PROJECT:?Set PROJECT to the GCP project for the board, for example PROJECT=my-agent-board}"
REGION="${REGION:-europe-west2}"
SERVICE="${SERVICE:-agent-board}"
SQL_INSTANCE="${SQL_INSTANCE:-agent-board}"
DB_NAME="agent_board"
DB_USER="agent_board"
QUEUE_NAME="agent-board"
REPOSITORY="${REGION}-docker.pkg.dev/${PROJECT}/agent-board"
RUN_ACCOUNT="agent-board-run@${PROJECT}.iam.gserviceaccount.com"
TASKS_ACCOUNT="agent-board-tasks@${PROJECT}.iam.gserviceaccount.com"
QUEUE="projects/${PROJECT}/locations/${REGION}/queues/${QUEUE_NAME}"
CONNECTION="${PROJECT}:${REGION}:${SQL_INSTANCE}"
ANTHROPIC_SECRET="${ANTHROPIC_SECRET:-projects/${PROJECT}/secrets/agent-board-anthropic-api-key}"
if [[ ! "${ANTHROPIC_SECRET}" =~ ^projects/([^/]+)/secrets/([^/:]+)$ ]]; then
  echo "ANTHROPIC_SECRET must look like projects/<project>/secrets/<name>" >&2
  exit 1
fi
ANTHROPIC_SECRET_PROJECT="${BASH_REMATCH[1]}"
ANTHROPIC_SECRET_NAME="${BASH_REMATCH[2]}"
