import base64
import hashlib
import secrets
import time
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import httpx
from agent_board.core.exceptions import BoardClientException
from agent_board.core.settings import (
    GOOGLE_OAUTH_CLIENT_ID,
    GOOGLE_OAUTH_CLIENT_SECRET,
    REQUEST_TIMEOUT_SECONDS,
    SIGN_IN_TIMEOUT_SECONDS,
)

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
DONE_PAGE = (
    b"<html><body style='font-family:sans-serif;padding:40px'>"
    b"<h2>Signed in to the agent board</h2>"
    b"<p>You can close this tab and go back to Claude Code.</p>"
    b"</body></html>"
)


@dataclass(frozen=True)
class GoogleTokens:
    id_token: str
    refresh_token: str


class RedirectServer(HTTPServer):
    query: dict[str, list[str]] = {}


class RedirectHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        query = parse_qs(urlparse(self.path).query)
        if "code" in query or "error" in query:
            RedirectServer.query = query
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(DONE_PAGE)


def sign_in_with_browser() -> GoogleTokens:
    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(16)
    server = RedirectServer(("127.0.0.1", 0), RedirectHandler)
    server.timeout = 1
    redirect_uri = f"http://127.0.0.1:{server.server_port}"
    webbrowser.open(
        authorize_url(redirect_uri=redirect_uri, verifier=verifier, state=state)
    )
    query = wait_for_redirect(server=server)
    server.server_close()
    if query.get("state", [""])[0] != state or "code" not in query:
        raise BoardClientException(
            message="Google sign-in did not finish. Try again."
        )
    return exchange_code(
        code=query["code"][0], verifier=verifier, redirect_uri=redirect_uri
    )


def authorize_url(redirect_uri: str, verifier: str, state: str) -> str:
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    return f"{AUTHORIZE_URL}?" + urlencode(
        {
            "client_id": GOOGLE_OAUTH_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
    )


def wait_for_redirect(server: RedirectServer) -> dict[str, list[str]]:
    RedirectServer.query = {}
    deadline = time.time() + SIGN_IN_TIMEOUT_SECONDS
    while not RedirectServer.query and time.time() < deadline:
        server.handle_request()
    return RedirectServer.query


def exchange_code(code: str, verifier: str, redirect_uri: str) -> GoogleTokens:
    body = request_tokens(
        form={
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    )
    id_token = body.get("id_token")
    refresh_token = body.get("refresh_token")
    if not isinstance(id_token, str) or not isinstance(refresh_token, str):
        raise BoardClientException(message="Google returned no sign-in tokens")
    return GoogleTokens(id_token=id_token, refresh_token=refresh_token)


def refresh_identity_token(refresh_token: str) -> str:
    body = request_tokens(
        form={"refresh_token": refresh_token, "grant_type": "refresh_token"}
    )
    id_token = body.get("id_token")
    if not isinstance(id_token, str):
        raise BoardClientException(
            message="Your agent board sign-in expired. Delete "
            "~/.config/agent-board/google-sign-in.json to sign in again."
        )
    return id_token


def request_tokens(form: dict[str, str]) -> dict[str, object]:
    response = httpx.post(
        TOKEN_URL,
        data={
            **form,
            "client_id": GOOGLE_OAUTH_CLIENT_ID,
            "client_secret": GOOGLE_OAUTH_CLIENT_SECRET,
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    body = response.json()
    if not isinstance(body, dict):
        raise BoardClientException(message="Google returned bad JSON")
    if not response.is_success:
        reason = body.get("error_description") or body.get("error")
        raise BoardClientException(message=f"Google sign-in failed: {reason}")
    return body
