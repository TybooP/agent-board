from app.core.requests import NoteRequest
from app.db.notes import save_note
from app.db.projects import fetch_member_project
from app.notify.notifiers import Notifier, SlackThread, render_note
from sqlalchemy.orm import Session


def post_note_to_board(
    session: Session, email: str, note: NoteRequest, notifier: Notifier
) -> None:
    text = render_note(email=email, repo=note.repo, text=note.text)
    if note.project_id is None:
        save_note(session=session, email=email, note=note)
        notifier.start_thread(text=text)
        return
    project = fetch_member_project(
        session=session, project_id=note.project_id, email=email
    )
    save_note(session=session, email=email, note=note)
    notifier.reply_in_thread(
        thread=SlackThread(
            channel=project.slack_channel, thread_ts=project.slack_thread_ts
        ),
        text=text,
    )
