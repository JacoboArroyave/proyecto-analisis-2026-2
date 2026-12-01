"""Puerto de resolución de aceleración óptima bajo presupuesto."""

from collections.abc import Sequence
from typing import Protocol

from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.stage import Stage


class AccelerationSolver(Protocol):
    """Contrato intercambiable para algoritmos de aceleración."""

    def execute(
        self,
        stages: Sequence[Stage],
        budget: int,
        *,
        record_trace: bool = False,
    ) -> AccelerationResult:
        ...
