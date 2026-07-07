"""Central logging setup: a human-readable log file next to the output
file, plus console output. Child module loggers (fetcher, robots,
pagination, cli) are all named "leadharvest.*" and propagate up to the
"leadharvest" logger configured here.
"""

import logging
from pathlib import Path


def setup_logging(out_path: str, verbose: bool = False) -> logging.Logger:
    logger = logging.getLogger("leadharvest")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.propagate = False
    logger.handlers.clear()

    file_formatter = logging.Formatter("%(asctime)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    log_path = Path(f"{out_path}.log")
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console_handler)

    # Full tracebacks go here only -- this logger has no console handler,
    # so unexpected errors never dump technical detail onto a
    # non-programmer's screen (see CLAUDE.md Language Conventions).
    file_only_logger = logging.getLogger("leadharvest.file_only")
    file_only_logger.setLevel(logging.DEBUG)
    file_only_logger.propagate = False
    file_only_logger.handlers.clear()
    file_only_logger.addHandler(file_handler)

    return logger
