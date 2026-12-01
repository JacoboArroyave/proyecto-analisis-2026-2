"""Orquestador de casos de uso que depende únicamente de abstracciones."""

from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from typing import Any

from auditoria.domain.audit_comparison_result import AuditComparisonResult
from auditoria.domain.audit_cover_result import AuditCoverResult
from auditoria.ports.audit_cover_solver import AuditCoverSolver
from auditoria.services.audit_comparator import AuditComparator
from ruta_optima.application.null_logger import NullLogger
from ruta_optima.application.ports.acceleration_solver import AccelerationSolver
from ruta_optima.application.ports.logger_port import LoggerPort
from ruta_optima.application.ports.result_exporter import ResultExporter
from ruta_optima.application.ports.scenario_reader import ScenarioReader
from ruta_optima.domain.acceleration_scenario import AccelerationScenario


class ScenarioRunner:
    """Coordina la lectura, resolución y exportación opcional de un escenario."""

    def __init__(
        self,
        *,
        reader: ScenarioReader,
        acceleration_solver: AccelerationSolver,
        greedy_solver: AuditCoverSolver,
        exact_solver: AuditCoverSolver,
        comparator: AuditComparator | None = None,
        logger: LoggerPort | None = None,
        exporter: ResultExporter | None = None,
    ) -> None:
        self._reader = reader
        self._acceleration_solver = acceleration_solver
        self._greedy_solver = greedy_solver
        self._exact_solver = exact_solver
        self._comparator = (
            comparator
            if comparator is not None
            else AuditComparator(greedy_solver, exact_solver)
        )
        self._logger: LoggerPort = logger if logger is not None else NullLogger()
        self._exporter = exporter

    def load_scenario(self, source: Path) -> AccelerationScenario:
        """Carga un escenario mediante el puerto ScenarioReader."""
        return self._reader.read(source)

    def run(
        self,
        source: Path,
        *,
        mode: str = "aceleracion",
        record_trace: bool = False,
        full_output: bool = False,
        log_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Carga un escenario desde origen y ejecuta el modo solicitado."""
        scenario = self.load_scenario(source)
        return self.run_scenario(
            scenario,
            mode=mode,
            record_trace=record_trace,
            full_output=full_output,
            log_dir=log_dir,
        )

    def run_scenario(
        self,
        scenario: AccelerationScenario,
        *,
        mode: str = "aceleracion",
        record_trace: bool = False,
        full_output: bool = False,
        log_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Ejecuta el modo solicitado sobre un escenario ya cargado."""
        effective_trace = bool(record_trace or full_output)

        if mode == "aceleracion":
            return self._run_acceleration(
                scenario,
                record_trace=effective_trace,
                full_output=full_output,
                log_dir=log_dir,
            )
        if mode == "auditoria-greedy":
            return self._run_audit_single(
                scenario,
                self._greedy_solver,
                record_trace=bool(effective_trace or self._exporter is not None),
                full_output=full_output,
            )
        if mode == "auditoria-fuerza-bruta":
            return self._run_audit_single(
                scenario,
                self._exact_solver,
                record_trace=effective_trace,
                full_output=full_output,
            )
        if mode == "auditoria":
            return self._run_audit_comparison(
                scenario,
                record_trace=bool(effective_trace or self._exporter is not None),
                full_output=full_output,
            )
        if mode == "todo":
            return {
                "scenario": scenario.source_name or "escenario",
                "parte_1_aceleracion": self._run_acceleration(
                    scenario,
                    record_trace=effective_trace,
                    full_output=full_output,
                    log_dir=log_dir,
                ),
                "parte_2_auditoria": self._run_audit_comparison(
                    scenario,
                    record_trace=bool(effective_trace or self._exporter is not None),
                    full_output=full_output,
                ),
            }
        raise ValueError(f"Modo no soportado: {mode}")

    def _run_acceleration(
        self,
        scenario: AccelerationScenario,
        *,
        record_trace: bool,
        full_output: bool,
        log_dir: Path | None,
    ) -> dict[str, Any]:
        start_time = perf_counter()
        result = self._acceleration_solver.execute(
            scenario.stages,
            scenario.budget,
            record_trace=record_trace,
        )
        elapsed_ms = (perf_counter() - start_time) * 1000

        if self._exporter is not None:
            exported = self._exporter.export_acceleration(
                scenario,
                result,
                round(elapsed_ms, 3),
                include_full_trace=record_trace,
            )
            self._logger.info(
                "Evidencias Parte 1 exportadas: %s",
                ", ".join(str(path) for path in exported),
            )

        output = asdict(result)
        output["execution_time_ms"] = round(elapsed_ms, 3)
        output["trace_enabled"] = record_trace
        output["trace_entries"] = len(result.dp_trace)
        output["dp_last_row_size"] = len(result.dp_last_row)
        if log_dir is not None:
            output["log_directory"] = str(log_dir)

        if not full_output:
            output.pop("dp_trace", None)
            output.pop("dp_last_row", None)

        return output

    def _run_audit_single(
        self,
        scenario: AccelerationScenario,
        solver: AuditCoverSolver,
        *,
        record_trace: bool,
        full_output: bool,
    ) -> dict[str, Any]:
        result = solver.solve(
            scenario.risk_universe,
            scenario.audit_interactions,
            record_trace=record_trace,
        )
        if self._exporter is not None:
            exported = self._exporter.export_audit(scenario, result)
            self._logger.info(
                "Evidencias Parte 2 (%s) exportadas: %s",
                solver.name,
                ", ".join(str(path) for path in exported),
            )
        return self._serialize_audit_result(result, full_output=full_output)

    def _run_audit_comparison(
        self,
        scenario: AccelerationScenario,
        *,
        record_trace: bool,
        full_output: bool,
    ) -> dict[str, Any]:
        comparison = self._comparator.compare(
            scenario.risk_universe,
            scenario.audit_interactions,
            scenario_name=scenario.source_name or "escenario",
            record_trace=record_trace,
        )
        if self._exporter is not None:
            exported = self._exporter.export_audit_comparison(scenario, comparison)
            self._logger.info(
                "Evidencias comparativas Parte 2 exportadas: %s",
                ", ".join(str(path) for path in exported),
            )
        return self._serialize_comparison(comparison, full_output=full_output)

    @staticmethod
    def _serialize_audit_result(
        result: AuditCoverResult,
        *,
        full_output: bool,
    ) -> dict[str, Any]:
        payload = asdict(result)
        payload["trace_entries"] = len(result.trace)
        if not full_output:
            payload.pop("trace", None)
        return payload

    def _serialize_comparison(
        self,
        comparison: AuditComparisonResult,
        *,
        full_output: bool,
    ) -> dict[str, Any]:
        return {
            "scenario": comparison.scenario,
            "universe_size": comparison.universe_size,
            "candidate_stages": comparison.candidate_stages,
            "max_coverage_per_stage_d": comparison.max_coverage_per_stage_d,
            "harmonic_bound_H_d": comparison.harmonic_bound_H_d,
            "harmonic_bound_H_r": comparison.harmonic_bound_H_r,
            "empirical_ratio": comparison.empirical_ratio,
            "respects_harmonic_bound": comparison.respects_harmonic_bound,
            "greedy": self._serialize_audit_result(
                comparison.greedy, full_output=full_output
            ),
            "fuerza_bruta": self._serialize_audit_result(
                comparison.exact, full_output=full_output
            ),
        }
