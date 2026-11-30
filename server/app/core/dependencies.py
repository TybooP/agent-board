from collections.abc import Generator

from app.answering.answer import AnsweringContext
from app.answering.dispatch import Dispatcher
from app.answering.summarize import SummaryContext
from app.board.replies import ReplyContext
from app.notify.notifiers import Notifier
from fastapi import Request
from sqlalchemy.orm import Session


def get_session(request: Request) -> Generator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


def get_dispatcher(request: Request) -> Dispatcher:
    return request.app.state.dispatcher


def get_notifier(request: Request) -> Notifier:
    return request.app.state.notifier


def get_answering_context(request: Request) -> AnsweringContext:
    return request.app.state.answering_context


def get_summary_context(request: Request) -> SummaryContext:
    return request.app.state.summary_context


def get_reply_context(request: Request) -> ReplyContext:
    return request.app.state.reply_context
