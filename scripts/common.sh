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
