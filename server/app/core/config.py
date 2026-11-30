import os
from typing import Literal

import dotenv
from sqlalchemy import URL

dotenv.load_dotenv()

ENVIRONMENT = os.getenv("ENVIRONMENT", "local")

ALLOWED_DOMAIN = os.environ["ALLOWED_DOMAIN"]
GCLOUD_CLIENT_ID = "32555940559.apps.googleusercontent.com"

DB_NAME = os.getenv("DB_NAME", "agent_board")
DB_USER = os.getenv("DB_USER", "agent_board")
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_HOST = os.environ["DB_HOST"]
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    database=DB_NAME,
    query={"host": DB_HOST, "port": str(DB_PORT)},
)

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]

DISPATCH_MODE = os.environ["DISPATCH_MODE"]
SERVICE_URL = os.getenv("SERVICE_URL", "")
TASKS_QUEUE = os.getenv("TASKS_QUEUE", "")
TASKS_SERVICE_ACCOUNT = os.getenv("TASKS_SERVICE_ACCOUNT", "")
TASK_DISPATCH_DEADLINE_SECONDS = 900

NOTIFIER = os.environ["NOTIFIER"]
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET", "")
SLACK_MIRROR_CHANNEL = os.getenv("SLACK_MIRROR_CHANNEL", "")
SLACK_REQUEST_MAX_AGE_SECONDS = 300

STAND_IN_MODEL = "claude-opus-5-5"
STAND_IN_EFFORT: Literal["low", "medium", "high"] = "high"
STAND_IN_MAX_TURNS = 40
STAND_IN_MAX_BUDGET_USD = 3.0
STAND_IN_TOOLS = ["Read", "Grep", "Glob"]

SUMMARY_MODEL = "claude-opus-5-5"
SUMMARY_MAX_TOKENS = 4000
SUMMARY_INTERVAL_SECONDS = 15 * 60
TRANSCRIPT_TAIL_MAX_CHARACTERS = 40_000

MAX_LLM_RETRIES = 3
LLM_BACKOFF_FACTOR = 2.0

CLONE_DEPTH = 50
GIT_LOG_LINES = 20

ACTIVE_WINDOW_SECONDS = 2 * 60 * 60
BRIEFING_NOTE_LIMIT = 15
BRIEFING_SUMMARY_LIMIT = 5
BRIEFING_LOOKBACK_DAYS = 7
HISTORY_SESSION_LIMIT = 10
HISTORY_NOTE_LIMIT = 40
SEARCH_RESULT_LIMIT = 10
QUESTIONS_PER_HOUR_LIMIT = 20

TOKEN_CACHE_SIZE = 1000
