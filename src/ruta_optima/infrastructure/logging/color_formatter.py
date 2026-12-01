"""Formateador de consola con color por nivel de log."""

import copy
import logging

try:
    from colorama import Fore, Style, init as _colorama_init
except ImportError:  # pragma: no cover - fallback sin colorama instalada
    _COLORS = {
        logging.DEBUG: "\033[90m",
        logging.INFO: "\033[34m",
        logging.WARNING: "\033[33m",
        logging.ERROR: "\033[31m",
        logging.CRITICAL: "\033[35m\033[1m",
    }
    _RESET_ALL = "\033[0m"
else:
    _COLORS = {
        logging.DEBUG: Fore.LIGHTBLACK_EX,
        logging.INFO: Fore.BLUE,
        logging.WARNING: Fore.YELLOW,
        logging.ERROR: Fore.RED,
        logging.CRITICAL: Fore.MAGENTA + Style.BRIGHT,
    }
    _RESET_ALL = Style.RESET_ALL
    _colorama_init(autoreset=True)


class ColorFormatter(logging.Formatter):
    """Formatter de consola que colorea únicamente el nombre del nivel."""

    def format(self, record: logging.LogRecord) -> str:
        colored_record = copy.copy(record)
        color = _COLORS.get(record.levelno, "")
        colored_record.levelname = f"{color}{record.levelname}{_RESET_ALL}"
        return super().format(colored_record)
