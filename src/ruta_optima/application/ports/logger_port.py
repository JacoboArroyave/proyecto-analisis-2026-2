"""Puerto mínimo de logging requerido por la capa de aplicación."""

from typing import Protocol


class LoggerPort(Protocol):
    """Contrato de logging desacoplado de la implementación concreta."""

    def info(self, message: str, *args: object) -> None:
        ...

    def debug(self, message: str, *args: object) -> None:
        ...
