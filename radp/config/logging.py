import logging
import sys
from logging.handlers import RotatingFileHandler

from radp.config.paths import LOG_DIR, LOG_PATH


class QuietSuccessfulHealthAccess(logging.Filter):
    """
    Drop only successful health access lines; retain failures/other requests.

    Uvicorn's access logger emits positional args as
    (client, method, path, http_version, status_code). Keep this filter
    fail-open if the record format changes: never hide unknown records.
    """

    _paths = frozenset({"/health", "/health/live", "/health/ready"})

    def filter(self, record: logging.LogRecord) -> bool:
        arguments = record.args
        if not isinstance(arguments, tuple) or len(arguments) < 5:
            return True
        try:
            method = str(arguments[1])
            path = str(arguments[2]).split("?", 1)[0]
            status_code = int(arguments[4])
        except (ValueError, TypeError, IndexError):
            return True
        return not (
            method == "GET"
            and path in self._paths
            and 200 <= status_code < 300
        )


DEFAULT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(level: int = logging.INFO) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(DEFAULT_FORMAT)
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    console.setLevel(level)
    file_handler = RotatingFileHandler(
        LOG_PATH, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(file_handler)
    logging.captureWarnings(True)
    # Uvicorn's access logger has its own handlers; attach a narrow filter
    # instead of disabling operational access logging altogether.
    access = logging.getLogger("uvicorn.access")
    if not any(
        isinstance(item, QuietSuccessfulHealthAccess)
        for item in access.filters
    ):
        access.addFilter(QuietSuccessfulHealthAccess())
