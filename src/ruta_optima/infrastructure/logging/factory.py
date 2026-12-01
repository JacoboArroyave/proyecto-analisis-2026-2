"""Funciones de fábrica para construir y configurar SafeLogger."""

from pathlib import Path

from ruta_optima.constants.base import (
    APPLICATION_LOGGER_NAME,
    DEFAULT_LOG_DIRECTORY,
    DEFAULT_LOG_LEVEL,
    TRACE_LOG_LEVEL,
)
from ruta_optima.infrastructure.logging.safe_logger import SafeLogger


def get_logger(
    name: str = APPLICATION_LOGGER_NAME,
    logs_path: Path = DEFAULT_LOG_DIRECTORY,
    level: int = DEFAULT_LOG_LEVEL,
) -> SafeLogger:
    """Crea un logger con la estructura histórica del proyecto."""
    return SafeLogger(name, logs_path, level)


def configure_logging(
    log_directory: Path = DEFAULT_LOG_DIRECTORY,
    *,
    enable_trace: bool = False,
) -> SafeLogger:
    """Configura y devuelve el logger principal para inyección de dependencias."""
    level = TRACE_LOG_LEVEL if enable_trace else DEFAULT_LOG_LEVEL
    logger = get_logger(APPLICATION_LOGGER_NAME, log_directory, level)
    logger.info(
        "Logging configurado (nivel=%s); directorio activo: %s",
        "DEBUG" if enable_trace else "INFO",
        log_directory,
    )
    return logger
