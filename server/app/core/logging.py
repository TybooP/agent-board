import json
import logging
import sys
from datetime import UTC, datetime


class GCPJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "severity": record.levelname,
            "timestamp": datetime.now(UTC).isoformat(),
            "logging.googleapis.com/sourceLocation": {
                "file": record.pathname,
                "line": record.lineno,
                "function": record.funcName,
            },
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        message = record.getMessage()
        try:
            parsed = json.loads(message)
            if isinstance(parsed, dict):
                log_entry.update(parsed)
            else:
                log_entry["message"] = message
        except (json.JSONDecodeError, TypeError):
            log_entry["message"] = message

        return json.dumps(log_entry)


def setup_logging(
    log_level: str = "INFO",
    use_json: bool = False,
) -> None:
    handler = logging.StreamHandler(sys.stdout)

    if use_json:
        handler.setFormatter(GCPJsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
            )
        )

    logging.root.handlers = []
    logging.root.addHandler(handler)
    logging.root.setLevel(log_level.upper())

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    logging.getLogger("httpcore2").setLevel(logging.WARNING)
    logging.getLogger("urllib3.connectionpool").setLevel(logging.ERROR)
