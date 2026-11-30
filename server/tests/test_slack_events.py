from app.board.slack_events import ThreadReply, parse_thread_reply


def build_payload(**event_overrides: object) -> dict[str, object]:
    event: dict[str, object] = {
        "type": "message",
        "channel_type": "im",
        "channel": "D123",
        "thread_ts": "1700000000.000100",
        "text": "  yes, that's right  ",
    }
    event.update(event_overrides)
    return {"type": "event_callback", "event": event}


def test_thread_reply_in_dm_is_read() -> None:
    assert parse_thread_reply(payload=build_payload()) == ThreadReply(
        channel="D123", thread_ts="1700000000.000100", text="yes, that's right"
    )


def test_bot_messages_are_ignored() -> None:
    assert parse_thread_reply(payload=build_payload(bot_id="B1")) is None


def test_messages_outside_threads_are_ignored() -> None:
    assert parse_thread_reply(payload=build_payload(thread_ts=None)) is None


def test_channel_messages_are_ignored() -> None:
    payload = build_payload(channel_type="channel")
    assert parse_thread_reply(payload=payload) is None
