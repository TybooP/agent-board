import httpx
from app.core.types import BoardException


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

    def user_email(self, user_id: str) -> str:
        body = self._call(method="users.info", payload={"user": user_id})
        user = body.get("user")
        profile = user.get("profile") if isinstance(user, dict) else None
        email = profile.get("email") if isinstance(profile, dict) else None
        if not isinstance(email, str):
            raise BoardException(message=f"Slack has no email for {user_id}")
        return email.lower()

    def post_message(self, channel: str, text: str, thread_ts: str = "") -> str:
        payload = {"channel": channel, "text": text, "unfurl_links": "false"}
        if thread_ts:
            payload["thread_ts"] = thread_ts
        body = self._call(method="chat.postMessage", payload=payload)
        message_ts = body.get("ts")
        if not isinstance(message_ts, str):
            raise BoardException(message="Slack returned no message timestamp")
        return message_ts

    def _call(self, method: str, payload: dict[str, str]) -> dict[str, object]:
        response = self._http.post(f"/{method}", data=payload)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or body.get("ok") is not True:
            raise BoardException(
                message=f"Slack {method} failed: {body.get('error', body)}"
            )
        return body
