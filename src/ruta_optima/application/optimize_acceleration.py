"""Caso de uso de aceleración óptima bajo presupuesto."""

from collections.abc import Sequence

from ruta_optima.application.null_logger import NullLogger
from ruta_optima.application.ports.logger_port import LoggerPort
from ruta_optima.domain.accelerated_stage import AcceleratedStage
from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.dp_trace_entry import DpTraceEntry
from ruta_optima.domain.stage import Stage


class OptimizeAcceleration:
    """Orquesta la solución exacta de mochila 0/1 para una cadena."""

    def __init__(self, logger: LoggerPort | None = None) -> None:
        self._logger: LoggerPort = logger if logger is not None else NullLogger()

    def execute(
        self,
        stages: Sequence[Stage],
        budget: int,
        *,
        record_trace: bool = False,
    ) -> AccelerationResult:
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
            raise ValueError("budget must be a non-negative integer")

        self._logger.info(
            "Iniciando optimizacion DP: %d etapas, presupuesto %d",
            len(stages),
            budget,
        )

        if not stages:
            empty_row = (0,) * (budget + 1)
            self._logger.info("Optimizacion finalizada: sin etapas que procesar")
            return AccelerationResult(
                base_duration=0,
                total_duration=0,
                total_cost=0,
                total_reduction=0,
                accelerated_stages=(),
                accelerated_stage_details=(),
                dp_trace=(),
                dp_last_row=empty_row,
            )

        reductions = [0] * (budget + 1)
        choices = [[False] * (budget + 1) for _ in stages]
        trace: list[DpTraceEntry] = []

        for stage_index, stage in enumerate(stages):
            previous = reductions[:]
            if record_trace:
                self._logger.debug(
                    "Procesando etapa %s (%d/%d): costo=%d, reduccion=%d",
                    stage.name,
                    stage_index + 1,
                    len(stages),
                    stage.cost,
                    stage.reduction,
                )
                for available_budget in range(budget + 1):
                    best = previous[available_budget]
                    decision = "skip"
                    if stage.cost <= available_budget:
                        candidate = previous[available_budget - stage.cost] + stage.reduction
                        if candidate > best:
                            best = candidate
                            decision = "take"
                            choices[stage_index][available_budget] = True
                    reductions[available_budget] = best
                    self._logger.debug(
                        "DP[%d][%d] = %d (%s)",
                        stage_index + 1,
                        available_budget,
                        best,
                        decision,
                    )
                    trace.append(
                        DpTraceEntry(
                            stage=stage.name,
                            stage_index=stage_index,
                            budget=available_budget,
                            reduction=best,
                            decision=decision,
                        )
                    )
            else:
                for available_budget in range(stage.cost, budget + 1):
                    candidate = previous[available_budget - stage.cost] + stage.reduction
                    if candidate > previous[available_budget]:
                        reductions[available_budget] = candidate
                        choices[stage_index][available_budget] = True

        selected_indices: list[int] = []
        remaining_budget = budget
        for stage_index in range(len(stages) - 1, -1, -1):
            if choices[stage_index][remaining_budget]:
                selected_indices.append(stage_index)
                remaining_budget -= stages[stage_index].cost
        selected_indices.reverse()

        selected_stages = [stages[index] for index in selected_indices]
        selected_names = tuple(stage.name for stage in selected_stages)
        total_reduction = reductions[budget]
        total_cost = sum(stage.cost for stage in selected_stages)
        base_duration = sum(stage.duration for stage in stages)
        selected_details = tuple(
            AcceleratedStage(stage.name, stage.cost, stage.reduction)
            for stage in selected_stages
        )

        self._logger.info(
            "Optimizacion finalizada: reduccion=%d, duracion=%d, costo=%d, etapas=%s",
            total_reduction,
            base_duration - total_reduction,
            total_cost,
            ", ".join(selected_names),
        )
        return AccelerationResult(
            base_duration=base_duration,
            total_duration=base_duration - total_reduction,
            total_cost=total_cost,
            total_reduction=total_reduction,
            accelerated_stages=selected_names,
            accelerated_stage_details=selected_details,
            dp_trace=tuple(trace),
            dp_last_row=tuple(reductions),
        )
