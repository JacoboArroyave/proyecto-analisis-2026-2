"""Adaptador de exportación de resultados y trazas a JSON estricto y CSV."""

import csv
import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any

from auditoria.domain.audit_comparison_result import AuditComparisonResult
from auditoria.domain.audit_cover_result import AuditCoverResult
from auditoria.domain.weighted_audit_comparison_result import (
    WeightedAuditComparisonResult,
)
from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.dag_comparison_result import DagComparisonResult
from ruta_optima.domain.joint_budget_result import JointBudgetResult


class FileResultExporter:
    """Persiste evidencias estructuradas de las partes base y variantes en un directorio."""

    def __init__(self, output_dir: Path) -> None:
        self._output_dir = output_dir

    def export_acceleration(
        self,
        scenario: AccelerationScenario,
        result: AccelerationResult,
        execution_time_ms: float,
        *,
        include_full_trace: bool = False,
    ) -> tuple[Path, ...]:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        prefix = self._dataset_prefix(scenario.source_name)
        written: list[Path] = []

        summary_path = self._output_dir / f"{prefix}_aceleracion.json"
        summary_payload = {
            "instancia": prefix,
            "archivo_fuente": scenario.source_name,
            "presupuesto_B": scenario.budget,
            "numero_etapas": len(scenario.stages),
            "base_duration": result.base_duration,
            "total_duration": result.total_duration,
            "total_cost": result.total_cost,
            "total_reduction": result.total_reduction,
            "accelerated_stages": list(result.accelerated_stages),
            "accelerated_stage_details": [
                asdict(detail) for detail in result.accelerated_stage_details
            ],
            "execution_time_ms": execution_time_ms,
            "dp_last_row": list(result.dp_last_row),
        }
        self._write_json(summary_path, summary_payload)
        written.append(summary_path)

        if include_full_trace:
            trace_path = self._output_dir / f"{prefix}_aceleracion_traza.json"
            trace_payload = {
                "instancia": prefix,
                "archivo_fuente": scenario.source_name,
                "presupuesto_B": scenario.budget,
                "numero_etapas": len(scenario.stages),
                "trace_entries": len(result.dp_trace),
                "dp_last_row": list(result.dp_last_row),
                "dp_trace": [asdict(entry) for entry in result.dp_trace],
            }
            self._write_json(trace_path, trace_payload)
            written.append(trace_path)

        csv_path = self._append_csv_metric(
            instance=prefix,
            part="parte_1_aceleracion",
            algorithm="dp_mochila_01",
            time_ms=execution_time_ms,
            value=result.total_reduction,
            metric="reduccion_maxima",
        )
        written.append(csv_path)
        return tuple(written)

    def export_audit(
        self,
        scenario: AccelerationScenario,
        result: AuditCoverResult,
    ) -> tuple[Path, ...]:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        prefix = self._dataset_prefix(scenario.source_name)
        written: list[Path] = []

        detail_path = self._output_dir / f"{prefix}_auditoria_{result.algorithm}.json"
        payload = {
            "instancia": prefix,
            "archivo_fuente": scenario.source_name,
            **asdict(result),
        }
        self._write_json(detail_path, payload)
        written.append(detail_path)

        csv_path = self._append_csv_metric(
            instance=prefix,
            part="parte_2_auditoria",
            algorithm=result.algorithm,
            time_ms=result.execution_time_ms,
            value=result.stage_count,
            metric="etapas_auditadas",
        )
        written.append(csv_path)
        return tuple(written)

    def export_audit_comparison(
        self,
        scenario: AccelerationScenario,
        comparison: AuditComparisonResult,
    ) -> tuple[Path, ...]:
        written: list[Path] = []
        written.extend(self.export_audit(scenario, comparison.greedy))
        written.extend(self.export_audit(scenario, comparison.exact))

        prefix = self._dataset_prefix(scenario.source_name)
        comparison_path = self._output_dir / f"{prefix}_auditoria_comparativa.json"
        payload = {
            "instancia": prefix,
            "archivo_fuente": scenario.source_name,
            **asdict(comparison),
        }
        self._write_json(comparison_path, payload)
        written.append(comparison_path)
        return tuple(dict.fromkeys(written))

    def export_weighted_audit_comparison(
        self,
        scenario: AccelerationScenario,
        comparison: WeightedAuditComparisonResult,
    ) -> tuple[Path, ...]:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        prefix = self._dataset_prefix(scenario.source_name)
        out_path = self._output_dir / f"{prefix}_variante1_auditoria_ponderada.json"
        payload = {
            "instancia": prefix,
            "archivo_fuente": scenario.source_name,
            **asdict(comparison),
        }
        self._write_json(out_path, payload)

        csv_path = self._append_csv_metric(
            instance=prefix,
            part="variante_1_auditoria_ponderada",
            algorithm=comparison.greedy.algorithm,
            time_ms=comparison.greedy.execution_time_ms,
            value=comparison.greedy.total_cost,
            metric="costo_auditoria",
        )
        self._append_csv_metric(
            instance=prefix,
            part="variante_1_auditoria_ponderada",
            algorithm=comparison.exact.algorithm,
            time_ms=comparison.exact.execution_time_ms,
            value=comparison.exact.total_cost,
            metric="costo_auditoria",
        )
        return (out_path, csv_path)

    def export_joint_budget(
        self,
        scenario: AccelerationScenario,
        result: JointBudgetResult,
    ) -> tuple[Path, ...]:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        prefix = self._dataset_prefix(scenario.source_name)
        out_path = self._output_dir / f"{prefix}_variante2_presupuesto_conjunto.json"
        payload = {
            "instancia": prefix,
            "archivo_fuente": scenario.source_name,
            **asdict(result),
        }
        self._write_json(out_path, payload)

        csv_path = self._append_csv_metric(
            instance=prefix,
            part="variante_2_presupuesto_conjunto",
            algorithm="conjunto_exacto",
            time_ms=result.execution_time_ms,
            value=result.exact.acceleration_reduction,
            metric="reduccion_tiempo",
        )
        self._append_csv_metric(
            instance=prefix,
            part="variante_2_presupuesto_conjunto",
            algorithm="conjunto_aproximado",
            time_ms=result.execution_time_ms,
            value=result.approximate.acceleration_reduction,
            metric="reduccion_tiempo",
        )
        return (out_path, csv_path)

    def export_dag_comparison(
        self,
        scenario: AccelerationScenario,
        comparison: DagComparisonResult,
    ) -> tuple[Path, ...]:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        prefix = self._dataset_prefix(scenario.source_name)
        out_path = self._output_dir / f"{prefix}_variante3_dag.json"
        payload = {
            "instancia": prefix,
            "archivo_fuente": scenario.source_name,
            **asdict(comparison),
        }
        self._write_json(out_path, payload)

        csv_path = self._append_csv_metric(
            instance=prefix,
            part="variante_3_dag",
            algorithm=comparison.exact.algorithm,
            time_ms=comparison.exact.execution_time_ms,
            value=comparison.exact.final_makespan,
            metric="makespan_final",
        )
        self._append_csv_metric(
            instance=prefix,
            part="variante_3_dag",
            algorithm=comparison.heuristic.algorithm,
            time_ms=comparison.heuristic.execution_time_ms,
            value=comparison.heuristic.final_makespan,
            metric="makespan_final",
        )
        return (out_path, csv_path)

    @staticmethod
    def _dataset_prefix(source_name: str) -> str:
        stem = Path(source_name).stem if source_name else "escenario"
        parts = stem.split("_")
        if len(parts) >= 2:
            return f"{parts[0]}_{parts[1]}"
        return stem

    @classmethod
    def _json_safe(cls, value: Any) -> Any:
        if isinstance(value, (frozenset, set)):
            return sorted(cls._json_safe(item) for item in value)
        if isinstance(value, (list, tuple)):
            return [cls._json_safe(item) for item in value]
        if isinstance(value, dict):
            return {str(k): cls._json_safe(v) for k, v in value.items()}
        if isinstance(value, float):
            if math.isinf(value):
                return "inf" if value > 0 else "-inf"
            if math.isnan(value):
                return None
        return value

    @classmethod
    def _write_json(cls, path: Path, payload: dict[str, Any]) -> None:
        sanitized = cls._json_safe(payload)
        with path.open(mode="w", encoding="utf-8") as file:
            json.dump(sanitized, file, indent=2, ensure_ascii=False, allow_nan=False)

    def _append_csv_metric(
        self,
        *,
        instance: str,
        part: str,
        algorithm: str,
        time_ms: float,
        value: int,
        metric: str,
    ) -> Path:
        csv_path = self._output_dir / "comparativa_rendimiento.csv"
        exists = csv_path.exists()
        with csv_path.open(mode="a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if not exists:
                writer.writerow(
                    ["instancia", "parte", "algoritmo", "tiempo_ms", "valor_obtenido", "metrica"]
                )
            writer.writerow([instance, part, algorithm, time_ms, value, metric])
        return csv_path
