"""Puerto de exportación y persistencia de resultados y trazas."""

from pathlib import Path
from typing import Protocol

from auditoria.domain.audit_comparison_result import AuditComparisonResult
from auditoria.domain.audit_cover_result import AuditCoverResult
from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.acceleration_scenario import AccelerationScenario


class ResultExporter(Protocol):
    """Contrato para persistir salidas de Parte 1 y Parte 2 sin acoplarse a disco."""

    def export_acceleration(
        self,
        scenario: AccelerationScenario,
        result: AccelerationResult,
        execution_time_ms: float,
        *,
        include_full_trace: bool = False,
    ) -> tuple[Path, ...]:
        ...

    def export_audit(
        self,
        scenario: AccelerationScenario,
        result: AuditCoverResult,
    ) -> tuple[Path, ...]:
        ...

    def export_audit_comparison(
        self,
        scenario: AccelerationScenario,
        comparison: AuditComparisonResult,
    ) -> tuple[Path, ...]:
        ...
