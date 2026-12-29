import logging
import sys


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure application logging without emitting sensitive PII."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
    )
    # Keep third-party HTTP client logs at WARNING to avoid leaking auth headers or payloads.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    return logging.getLogger("lead_management")
