from app.core.types import QuestionRecord, StandInAnswer


def render_question_asked(question: QuestionRecord) -> str:
    return (
        f":speech_balloon: *{question.asker_email}* asked "
        f"*{question.recipient_email}*'s agent about `{question.repo}`:\n"
        f"{quote(text=question.text)}"
    )


def render_question_answered(question: QuestionRecord) -> str:
    answerer = (
        f"{question.recipient_email} (in person)"
        if question.answered_by == "human"
        else f"{question.recipient_email}'s stand-in"
    )
    return (
        f":white_check_mark: *{answerer}* answered "
        f"*{question.asker_email}*:\n{quote(text=question.text)}\n\n"
        f"{question.answer}"
    )


def render_escalation(question: QuestionRecord, guess: StandInAnswer) -> str:
    return (
        f"*{question.asker_email}*'s agent asked you a question about "
        f"`{question.repo}`, and your stand-in needs you:\n"
        f"{quote(text=question.text)}\n\n"
        f"*Why it needs you:* {guess.reason}\n"
        f"*Its best guess:* {guess.answer}\n\n"
        "Reply in this thread. Your reply goes back to their agent, "
        'so "yes, that\'s right" is a fine answer.'
    )


def render_confirmation(question: QuestionRecord, answer: StandInAnswer) -> str:
    return (
        f"*{question.asker_email}* marked a question to you as blocking, "
        "so your stand-in answered it straight away:\n"
        f"{quote(text=question.text)}\n\n"
        f"*Its answer:* {answer.answer}\n\n"
        "If that is wrong, reply in this thread with the right answer. "
        "If it is right, you do not need to do anything."
    )


def quote(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.splitlines())
