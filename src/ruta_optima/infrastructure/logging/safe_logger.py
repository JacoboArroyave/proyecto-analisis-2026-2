"""Logger de aplicación con archivos históricos únicos por corrida y stderr."""

import logging
import sys
from datetime import datetime
from pathlib import Path

from ruta_optima.constants.base import (
    DATE_FORMAT,
    DEFAULT_LOG_DIRECTORY,
    DEFAULT_LOG_LEVEL,
)
from ruta_optima.infrastructure.logging.color_formatter import ColorFormatter


class SafeLogger:
    """Implementación de LoggerPort con trazabilidad histórica sin sobrescribir corridas."""

    def __init__(
        self,
        name: str,
        logs_path: Path = DEFAULT_LOG_DIRECTORY,
        level: int = DEFAULT_LOG_LEVEL,
    ) -> None:
        self._logger = self._setup_logger(name, logs_path, level)

    def _setup_logger(self, name: str, logs_path: Path, level: int) -> logging.Logger:
        current_time = datetime.now()
        hour_dir = (
            Path(logs_path)
            / current_time.strftime("%d_%m_%Y")
            / f"{current_time.strftime('%H')}hrs"
        )
        hour_dir.mkdir(parents=True, exist_ok=True)

        run_id = current_time.strftime("%Y%m%d_%H%M%S_%f")
        detailed_log_file = self._unique_log_path(hour_dir, name, run_id)
        last_log_file = Path(logs_path) / f"last_{name}.log"
        last_log_file.parent.mkdir(parents=True, exist_ok=True)

        logger = logging.getLogger(name)
        logger.setLevel(level)
        logger.propagate = False
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)

        plain_formatter = logging.Formatter(
            "%(asctime)s [%(name)s] %(levelname)s %(processName)s: %(message)s",
            datefmt=DATE_FORMAT,
        )
        colored_formatter = ColorFormatter(
            "%(levelname)s (%(asctime)s): %(message)s",
            datefmt="%H:%M:%S",
        )

        detailed_handler = logging.FileHandler(
            detailed_log_file,
            mode="w",
            encoding="utf-8",
        )
        detailed_handler.setLevel(level)
        detailed_handler.setFormatter(plain_formatter)

        last_handler = logging.FileHandler(
            last_log_file,
            mode="w",
            encoding="utf-8",
        )
        last_handler.setLevel(level)
        last_handler.setFormatter(plain_formatter)

        # stderr mantiene stdout limpio para que la CLI emita JSON válido.
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(colored_formatter)

        logger.addHandler(detailed_handler)
        logger.addHandler(last_handler)
        logger.addHandler(console_handler)
        return logger

    @staticmethod
    def _unique_log_path(hour_dir: Path, name: str, run_id: str) -> Path:
        candidate = hour_dir / f"{name}_{run_id}.log"
        suffix = 1
        while candidate.exists():
            candidate = hour_dir / f"{name}_{run_id}_{suffix}.log"
            suffix += 1
        return candidate

    def debug(self, message: object, *args: object) -> None:
        self._logger.debug(self._safe_message(message), *args)

    def info(self, message: object, *args: object) -> None:
        self._logger.info(self._safe_message(message), *args)

    def warning(self, message: object, *args: object) -> None:
        self._logger.warning(self._safe_message(message), *args)

    def error(self, message: object, *args: object) -> None:
        self._logger.error(self._safe_message(message), *args)

    def critical(self, message: object, *args: object) -> None:
        self._logger.critical(self._safe_message(message), *args)

    @staticmethod
    def _safe_message(message: object) -> str:
        try:
            return str(message).encode("utf-8", errors="replace").decode("utf-8")
        except Exception:
            return "[Objeto no representable]"
