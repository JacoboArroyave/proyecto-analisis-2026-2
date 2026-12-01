"""Constantes globales centralizadas de la aplicación."""

import logging
from pathlib import Path

DEFAULT_SCENARIO_PATH = Path("data/entrada_G3_mochila_20_nodos.json")
DEFAULT_LOG_DIRECTORY = Path("logs")
DEFAULT_LOG_LEVEL = logging.INFO
TRACE_LOG_LEVEL = logging.DEBUG
APPLICATION_LOGGER_NAME = "ruta_optima"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
