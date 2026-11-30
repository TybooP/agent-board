from datetime import datetime

from app.core.types import (
    ConnectionRecord,
    NoteRecord,
    OrgContextRecord,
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
        f"- WAITING FOR THE USER · question `{question.question_id}` from "
        f"{question.asker_email}: {question.text}\n"
        f"  Summary: {brief(question=question)}\n"
        f"  Details: {details_link(question_id=question.question_id)}"
        f"{render_conversation(question=question)}\n"
        "  Reply with `reply_to_question` only in the user's own words. Set "
        "`asks_back` when they ask something back."
    )


def brief(question: QuestionRecord) -> str:
    text = question.summary or question.stand_in_guess or question.answer
    flat = " ".join(text.split())
    return flat if len(flat) <= 280 else f"{flat[:279]}…"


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
    link = details_link(question_id=question.question_id)
    if question.status == "clarifying":
        return (
            f"- WAITING FOR THE USER · {question.recipient_email} asked back "
            f"about your question `{question.question_id}`: {question.text}\n"
            f"  They asked: {question.messages[-1].text}\n"
            f"  Details: {link}\n"
            "  Answer with `reply_to_question` from facts in this session or "
            "the user's own words. Check with the user before you agree to "
            "anything."
        )
    answerer = (
        question.recipient_email
        if question.answered_by == "human"
        else f"{question.recipient_email}'s stand-in (not confirmed by them)"
    )
    return (
        f"- {answerer} answered your question: {question.text}\n"
        f"  Answer: {question.answer}\n"
        f"  Details: {link}"
    )


def render_sent_to_me(question: QuestionRecord) -> str:
    if question.status == "escalated":
        return render_open_escalation(question=question)
    return (
        f"- Your stand-in answered {question.asker_email} for you "
        f"(question `{question.question_id}`): {question.text}\n"
        f"  Summary: {brief(question=question)}\n"
        f"  Details: {details_link(question_id=question.question_id)}\n"
        "  Tell the user in one line. If they say it is wrong, correct it "
        "with `reply_to_question`."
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


def render_related_work(
    connections: tuple[ConnectionRecord, ...], viewer_email: str
) -> str:
    if not connections:
        return ""
    return "# Related and conflicting work across the team\n\n" + "\n\n".join(
        render_connection(connection=connection, viewer_email=viewer_email)
        for connection in connections
    )


def render_connection(connection: ConnectionRecord, viewer_email: str) -> str:
    if connection.first_email == viewer_email:
        email, repo, goal = (
            connection.second_email,
            connection.second_repo,
            connection.second_goal,
        )
    else:
        email, repo, goal = (
            connection.first_email,
            connection.first_repo,
            connection.first_goal,
        )
    label = "CONFLICT" if connection.kind == "conflict" else "RELATED WORK"
    return (
        f"- {label} · {email} in `{repo}`: "
        f"{goal or '(goal not summarised yet)'}\n"
        f"  Why: {connection.reason}\n"
        f"  Suggestion: {connection.suggestion}"
    )


def render_org_context(items: tuple[OrgContextRecord, ...]) -> str:
    if not items:
        return ""
    return "# Context from the team\n\n" + "\n\n".join(
        f"- ORG CONTEXT · {item.author_email}, {item.kind} in `{item.repo}`: "
        f"{item.text}\n  Why it matters here: {item.why}"
        for item in items
    )
