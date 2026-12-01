"""Entidades de dominio del módulo de auditoría."""

from .audit_comparison_result import AuditComparisonResult
from .audit_cover_result import AuditCoverResult
from .audit_trace_step import AuditTraceStep
from .weighted_audit_comparison_result import WeightedAuditComparisonResult
from .weighted_audit_option import WeightedAuditOption
from .weighted_audit_result import WeightedAuditResult
from .weighted_audit_trace_step import WeightedAuditTraceStep

__all__ = [
    "AuditComparisonResult",
    "AuditCoverResult",
    "AuditTraceStep",
    "WeightedAuditComparisonResult",
    "WeightedAuditOption",
    "WeightedAuditResult",
    "WeightedAuditTraceStep",
]
