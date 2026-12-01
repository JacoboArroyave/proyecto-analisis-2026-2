"""Implementación nula del puerto de logging."""


class NullLogger:
    """Logger no-op para ejecuciones puras y pruebas unitarias."""

    def info(self, message: str, *args: object) -> None:
        return None

    def debug(self, message: str, *args: object) -> None:
        return None
