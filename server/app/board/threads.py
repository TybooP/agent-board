from app.core.types import QuestionRecord
from app.db.questions import save_slack_thread
from app.notify.notifiers import Notifier, SlackThread, render_question_asked
from sqlalchemy.orm import Session


def start_question_thread(
    session: Session, question: QuestionRecord, notifier: Notifier
) -> SlackThread:
    thread = notifier.start_thread(
        text=render_question_asked(question=question)
    )
    if thread.thread_ts:
        save_slack_thread(
            session=session,
            question_id=question.question_id,
            channel=thread.channel,
            thread_ts=thread.thread_ts,
        )
    return thread
