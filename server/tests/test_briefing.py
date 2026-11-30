from app.utils.briefing import render_briefing, render_inbox
from factories import build_question


def test_empty_inbox_renders_nothing() -> None:
    assert render_inbox(answers_for_me=(), sent_to_me=()) == ""


def test_stand_in_answers_are_marked_unconfirmed() -> None:
    text = render_inbox(answers_for_me=(build_question(),), sent_to_me=())
    assert "stand-in (not confirmed by them)" in text
    assert "sim/scheduler.py" in text


def test_escalations_tell_the_recipient_how_to_reply() -> None:
    question = build_question(
        status="escalated", answered_by=None, stand_in_guess="Probably yes"
    )
    text = render_inbox(answers_for_me=(), sent_to_me=(question,))
    assert "reply_to_question" in text
    assert "Probably yes" in text


def test_quiet_repository_says_so() -> None:
    text = render_briefing(
        repo="github.com/acme/engine",
        active=(),
        notes=(),
        summaries=(),
        escalations=(),
    )
    assert "Nobody else has used the board" in text
