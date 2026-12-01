"""Entidades de dominio del módulo de auditoría."""

from .audit_comparison_result import AuditComparisonResult
from .audit_cover_result import AuditCoverResult
from .audit_trace_step import AuditTraceStep

__all__ = [
    "AuditComparisonResult",
    "AuditCoverResult",
    "AuditTraceStep",
]
