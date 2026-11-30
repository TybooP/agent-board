import httpx
from agent_board.core.exceptions import BoardClientException
from agent_board.core.identity import fetch_identity_token
from agent_board.core.settings import BOARD_URL, REQUEST_TIMEOUT_SECONDS

type JsonValue = str | int | bool


def post_to_board(path: str, body: dict[str, JsonValue]) -> dict[str, object]:
    response = httpx.post(
        f"{board_url()}{path}",
        json=body,
        headers=auth_headers(),
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    return read_response(response=response)


def get_from_board(path: str, params: dict[str, str]) -> dict[str, object]:
    response = httpx.get(
        f"{board_url()}{path}",
        params=params,
        headers=auth_headers(),
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    return read_response(response=response)


def read_text(body: dict[str, object]) -> str:
    text = body.get("text")
    if not isinstance(text, str):
        raise BoardClientException(message="The board returned no text")
    return text


def board_url() -> str:
    if "REPLACE-ME" in BOARD_URL:
        raise BoardClientException(
            message="The agent board URL is not set. Deploy the server, then "
            "run `make set-board-url URL=...` and push the plugin."
        )
    return BOARD_URL


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {fetch_identity_token()}"}


def read_response(response: httpx.Response) -> dict[str, object]:
    if response.is_success:
        body = response.json()
        if not isinstance(body, dict):
            raise BoardClientException(message="The board returned bad JSON")
        return body
    try:
        message = response.json().get("message") or response.text
    except ValueError:
        message = response.text
    raise BoardClientException(
        message=f"The board refused the request ({response.status_code}): "
        f"{message}"
    )
