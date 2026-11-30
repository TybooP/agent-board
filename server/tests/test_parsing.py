import pytest
from app.core.exceptions import BoardException
from app.utils.parsing import parse_stand_in_answer, parse_summary


def test_parse_stand_in_answer_reads_all_fields() -> None:
    answer = parse_stand_in_answer(
        output={
            "answer": " It retries twice. ",
            "needs_human": False,
            "reason": "Found in code",
            "sources": ["sim/scheduler.py"],
        }
    )
    assert answer.answer == "It retries twice."
    assert answer.needs_human is False
    assert answer.sources == ("sim/scheduler.py",)


@pytest.mark.parametrize(
    "output",
    [
        None,
        "text",
        {"answer": "", "needs_human": False, "reason": "", "sources": []},
        {"answer": "x", "needs_human": "no", "reason": "", "sources": []},
        {"answer": "x", "needs_human": True, "reason": "", "sources": [1]},
    ],
)
def test_parse_stand_in_answer_rejects_bad_output(output: object) -> None:
    with pytest.raises(BoardException):
        parse_stand_in_answer(output=output)


def test_parse_summary_splits_goal_from_body() -> None:
    goal, summary = parse_summary(
        text="Goal: Fix the retry bug\n- Done: found the cause"
    )
    assert goal == "Fix the retry bug"
    assert summary == "- Done: found the cause"


def test_parse_summary_rejects_text_without_goal() -> None:
    with pytest.raises(BoardException):
        parse_summary(text="Some summary\nwith no goal line")
