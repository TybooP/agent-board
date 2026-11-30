# ruff: noqa: E501
import anthropic
from app.core.config import REPLY_INTENT_MAX_TOKENS, REPLY_INTENT_MODEL
from app.core.types import BoardException, QuestionRecord
from app.utils.retry import retry


class ReplyIntentModel:
    _BETAS = ["server-side-fallback-2026-07-01"]

    SYSTEM_INSTRUCTION = """A colleague's agent asked a person a question on the team board. The person replied in a Slack thread. Decide what the reply does.

- `answer`: the reply answers or decides the question. This includes yes, no, go ahead, approvals, refusals, conditions, partial answers, and pointers to where the answer is.
- `ask_back`: the reply asks the colleague for something the person needs before they can answer.

A reply that answers and also asks a passing question is an `answer`.

Output exactly one word: answer or ask_back."""

    PROMPT = """The question: {question}

The stand-in agent's summary: {summary}

The conversation so far:
{conversation}

The person's new reply:
<reply>
{reply}
</reply>"""

    @classmethod
    def render(cls, question: QuestionRecord, reply: str) -> tuple[str, str]:
        conversation = (
            "\n".join(
                f"- {message.author_email}: {message.text}"
                for message in question.messages
            )
            or "(none)"
        )
        return cls.SYSTEM_INSTRUCTION, cls.PROMPT.format(
            question=question.text,
            summary=question.summary or "(none)",
            conversation=conversation,
            reply=reply,
        )

    @classmethod
    @retry
    def generate(
        cls, question: QuestionRecord, reply: str, client: anthropic.Anthropic
    ) -> bool:
        system, prompt = cls.render(question=question, reply=reply)
        response = client.beta.messages.create(
            model=REPLY_INTENT_MODEL,
            max_tokens=REPLY_INTENT_MAX_TOKENS,
            betas=cls._BETAS,
            fallbacks="default",
            output_config={"effort": "low"},
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(
            block.text for block in response.content if block.type == "text"
        )
        intent = text.strip().strip(".`").lower()
        if intent not in ("answer", "ask_back"):
            raise BoardException(
                message=f"The reply intent was not understood: {text[:100]}"
            )
        return intent == "ask_back"
