from datetime import datetime

from app.core.types import (
    NoteRecord,
    QuestionRecord,
    SearchHit,
    SessionRecord,
)
from app.utils.links import details_link


def render_briefing(
    repo: str,
    active: tuple[SessionRecord, ...],
    notes: tuple[NoteRecord, ...],
    summaries: tuple[SessionRecord, ...],
    escalations: tuple[QuestionRecord, ...],
) -> str:
    sections = [f"# Team board for {repo}"]
    if active:
        sections.append(
            "## Teammates working here now\n" + render_active(sessions=active)
        )
    if notes:
        sections.append(
            "## Recent notes from teammates\n" + render_notes(notes=notes)
        )
    if summaries:
        sections.append(
            "## Recent sessions by teammates\n"
            + render_sessions(sessions=summaries)
        )
    if escalations:
        sections.append(
            "## Questions waiting for you\n"
            + "\n\n".join(
                render_open_escalation(question=question)
                for question in escalations
            )
        )
    if len(sections) == 1:
        sections.append(
            "Nobody else has used the board in this repository recently."
        )
    return "\n\n".join(sections)


def render_active(sessions: tuple[SessionRecord, ...]) -> str:
    if not sessions:
        return "Nobody else is working in this repository right now."
    return "\n".join(
        f"- {session.email} on `{session.branch or 'no branch'}` "
        f"(last active {render_time(moment=session.updated_at)}): "
        f"{session.goal or 'goal not summarised yet'}"
        for session in sessions
    )


def render_open_escalation(question: QuestionRecord) -> str:
    return (
        f"- Question `{question.question_id}` from {question.asker_email}: "
        f"{question.text}\n  Your stand-in's guess: {question.stand_in_guess}"
        f"{render_conversation(question=question)}"
        f"\n  Details: {details_link(question_id=question.question_id)}"
        "\n  Answer it, or ask them something back, with the "
        "`reply_to_question` tool."
    )


def render_conversation(question: QuestionRecord) -> str:
    if not question.messages:
        return ""
    return "\n  Conversation so far:" + "".join(
        f"\n  - {message.author_email}: {message.text}"
        for message in question.messages
    )


def render_inbox(
    answers_for_me: tuple[QuestionRecord, ...],
    sent_to_me: tuple[QuestionRecord, ...],
) -> str:
    items = [
        render_answer_for_me(question=question) for question in answers_for_me
    ]
    items.extend(
        render_sent_to_me(question=question)
        for question in sent_to_me
        if question.answered_by != "human"
    )
    if not items:
        return ""
    return "# New on the team board\n\n" + "\n\n".join(items)


def render_answer_for_me(question: QuestionRecord) -> str:
    if question.status == "clarifying":
        return (
            f"- {question.recipient_email} asked you back about your question "
            f"`{question.question_id}`: {question.text}\n"
            f"  They asked: {question.messages[-1].text}\n"
            "  Answer them with the `reply_to_question` tool. Use facts from "
            "this session or the user's own words, and check with the user "
            "before you agree to anything."
        )
    answerer = (
        question.recipient_email
        if question.answered_by == "human"
        else f"{question.recipient_email}'s stand-in (not confirmed by them)"
    )
    sources = (
        f"\n  Sources: {', '.join(question.sources)}"
        if question.sources
        else ""
    )
    return (
        f"- {answerer} answered your question: {question.text}\n"
        f"  Answer: {question.answer}{sources}"
    )


def render_sent_to_me(question: QuestionRecord) -> str:
    if question.status == "escalated":
        return render_open_escalation(question=question)
    return (
        f"- Your stand-in answered {question.asker_email} for you "
        f"(question `{question.question_id}`): {question.text}\n"
        f"  It said: {question.answer}\n"
        "  If that is wrong, correct it with the `reply_to_question` tool."
    )


def render_search(hits: tuple[SearchHit, ...]) -> str:
    if not hits:
        return "Nothing on the board matches that search."
    return "\n\n".join(
        f"- {hit.email} · {hit.kind} · {hit.repo} · "
        f"{render_time(moment=hit.created_at)}\n  {hit.text}"
        for hit in hits
    )


def render_sessions(sessions: tuple[SessionRecord, ...]) -> str:
    if not sessions:
        return "(none)"
    return "\n\n".join(render_session(session=session) for session in sessions)


def render_session(session: SessionRecord) -> str:
    lines = [
        f"- {render_time(moment=session.updated_at)} · {session.repo}"
        f" @ {session.branch or 'no branch'} · {session.status}",
        f"  Goal: {session.goal or '(not summarised yet)'}",
    ]
    if session.summary:
        lines.append(f"  Summary: {session.summary}")
    if session.uncommitted:
        lines.append(f"  Uncommitted changes: {session.uncommitted}")
    return "\n".join(lines)


def render_notes(notes: tuple[NoteRecord, ...]) -> str:
    if not notes:
        return "(none)"
    return "\n".join(
        f"- {render_time(moment=note.created_at)} · {note.kind} · "
        f"{note.repo}: {note.text}"
        for note in notes
    )


def render_time(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%d %H:%M %Z")
