import sys
from datetime import datetime

from agent_board.core.api import BoardClientException, create_board_key

CLOUD_SETUP = (
    "Add this line to your cloud environment's variables. Add "
    "AGENT_BOARD_SHARE=1 as well to share every cloud session. The key "
    "works until {expiry}."
)


def main() -> None:
    try:
        body = create_board_key()
    except BoardClientException as error:
        print(f"Agent board: {error.message}", file=sys.stderr)
        sys.exit(1)
    key = body.get("key")
    expires_at = body.get("expires_at")
    if not isinstance(key, str) or not isinstance(expires_at, int):
        print("Agent board: the board returned no key", file=sys.stderr)
        sys.exit(1)
    expiry = datetime.fromtimestamp(expires_at).date().isoformat()
    print(CLOUD_SETUP.format(expiry=expiry), file=sys.stderr)
    print(f"AGENT_BOARD_KEY={key}")
