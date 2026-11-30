import functools
import logging
import random
import time
from collections.abc import Callable
from types import FunctionType

import anthropic
from app.core.config import LLM_BACKOFF_FACTOR, MAX_LLM_RETRIES
from app.core.exceptions import BoardException
from claude_agent_sdk import ClaudeSDKError

logger = logging.getLogger(__name__)

RETRYABLE_ERRORS = (
    BoardException,
    ClaudeSDKError,
    anthropic.RateLimitError,
    anthropic.InternalServerError,
    anthropic.APIConnectionError,
)


def retry[**P, T](func: Callable[P, T]) -> Callable[P, T]:
    function_name = (
        func.__qualname__ if isinstance(func, FunctionType) else repr(func)
    )

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        for attempt in range(1, MAX_LLM_RETRIES + 1):
            try:
                return func(*args, **kwargs)
            except RETRYABLE_ERRORS as error:
                if attempt == MAX_LLM_RETRIES:
                    raise BoardException(
                        message=f"{function_name} failed after {attempt} "
                        f"attempts: {error}"
                    ) from error
                delay = LLM_BACKOFF_FACTOR**attempt * (0.5 + random.random())
                logger.warning(
                    f"{function_name} attempt {attempt} failed, retrying in "
                    f"{delay:.1f}s: {str(error)[:300]}"
                )
                time.sleep(delay)
        raise BoardException(message=f"{function_name} never ran")

    return wrapper
