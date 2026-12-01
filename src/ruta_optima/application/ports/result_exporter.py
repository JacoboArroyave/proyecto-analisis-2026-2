"""Puerto de exportación y persistencia de resultados y trazas."""

from pathlib import Path
from typing import Protocol

from auditoria.domain.audit_comparison_result import AuditComparisonResult
from auditoria.domain.audit_cover_result import AuditCoverResult
from auditoria.domain.weighted_audit_comparison_result import (
    WeightedAuditComparisonResult,
)
from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.dag_comparison_result import DagComparisonResult
from ruta_optima.domain.joint_budget_result import JointBudgetResult


class ResultExporter(Protocol):
    """Contrato para persistir salidas base y variantes sin acoplarse a disco."""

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

    def export_weighted_audit_comparison(
        self,
        scenario: AccelerationScenario,
        comparison: WeightedAuditComparisonResult,
    ) -> tuple[Path, ...]:
        ...

    def export_joint_budget(
        self,
        scenario: AccelerationScenario,
        result: JointBudgetResult,
    ) -> tuple[Path, ...]:
        ...

    def export_dag_comparison(
        self,
        scenario: AccelerationScenario,
        comparison: DagComparisonResult,
    ) -> tuple[Path, ...]:
        ...
