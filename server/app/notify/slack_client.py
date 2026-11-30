import httpx
from app.core.exceptions import BoardException


class SlackClient:
    def __init__(self, bot_token: str):
        self._http = httpx.Client(
            base_url="https://slack.com/api",
            headers={"Authorization": f"Bearer {bot_token}"},
            timeout=20.0,
        )

    def lookup_user_id(self, email: str) -> str:
        body = self._call(
            method="users.lookupByEmail", payload={"email": email}
        )
        user = body.get("user")
        if not isinstance(user, dict) or not isinstance(user.get("id"), str):
            raise BoardException(message=f"Slack has no user for {email}")
        return user["id"]

    def open_direct_message(self, user_id: str) -> str:
        body = self._call(
            method="conversations.open", payload={"users": user_id}
        )
        channel = body.get("channel")
        if not isinstance(channel, dict) or not isinstance(
            channel.get("id"), str
        ):
            raise BoardException(message="Slack did not open a DM channel")
        return channel["id"]

    def post_message(self, channel: str, text: str, thread_ts: str = "") -> str:
        payload = {"channel": channel, "text": text, "unfurl_links": False}
        if thread_ts:
            payload["thread_ts"] = thread_ts
        body = self._call(method="chat.postMessage", payload=payload)
        message_ts = body.get("ts")
        if not isinstance(message_ts, str):
            raise BoardException(message="Slack returned no message timestamp")
        return message_ts

    def _call(
        self, method: str, payload: dict[str, str | bool]
    ) -> dict[str, object]:
        response = self._http.post(f"/{method}", json=payload)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or body.get("ok") is not True:
            raise BoardException(
                message=f"Slack {method} failed: {body.get('error', body)}"
            )
        return body
