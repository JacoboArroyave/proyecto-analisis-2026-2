"""Caso de uso de la Variante 2: optimización conjunta bajo presupuesto compartido."""

from collections.abc import Sequence
from time import perf_counter

from auditoria.domain.weighted_audit_option import WeightedAuditOption
from auditoria.domain.weighted_audit_result import WeightedAuditResult
from auditoria.ports.weighted_audit_solver import WeightedAuditSolver
from ruta_optima.application.null_logger import NullLogger
from ruta_optima.application.ports.acceleration_solver import AccelerationSolver
from ruta_optima.application.ports.logger_port import LoggerPort
from ruta_optima.domain.acceleration_result import AccelerationResult
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.joint_budget_result import JointBudgetResult
from ruta_optima.domain.joint_plan_outcome import JointPlanOutcome


class OptimizeJointBudget:
    """Evalúa asignación conjunta exacta (B - a*) vs. aproximada vía DP[n][B - a_voraz]."""

    def __init__(
        self,
        acceleration_solver: AccelerationSolver,
        exact_audit_solver: WeightedAuditSolver,
        greedy_audit_solver: WeightedAuditSolver,
        logger: LoggerPort | None = None,
    ) -> None:
        self._acceleration_solver = acceleration_solver
        self._exact_audit_solver = exact_audit_solver
        self._greedy_audit_solver = greedy_audit_solver
        self._logger: LoggerPort = logger if logger is not None else NullLogger()

    def execute(
        self,
        scenario: AccelerationScenario,
        options: Sequence[WeightedAuditOption],
        *,
        joint_budget: int | None = None,
        record_trace: bool = False,
    ) -> JointBudgetResult:
        start_time = perf_counter()
        budget_total = joint_budget if joint_budget is not None else scenario.joint_budget
        if (
            budget_total is None
            or isinstance(budget_total, bool)
            or not isinstance(budget_total, int)
            or budget_total < 0
        ):
            raise ValueError("joint_budget must be a non-negative integer")

        universe = scenario.risk_universe
        base_duration = sum(stage.duration for stage in scenario.stages)

        exact_audit = self._exact_audit_solver.solve(
            universe, options, record_trace=record_trace
        )
        greedy_audit = self._greedy_audit_solver.solve(
            universe, options, record_trace=record_trace
        )

        dp_exact: AccelerationResult | None = None
        exact_outcome = self._build_exact_outcome(
            scenario=scenario,
            budget_total=budget_total,
            base_duration=base_duration,
            audit_result=exact_audit,
            record_trace=record_trace,
        )
        if exact_outcome.feasible:
            rem_exact = exact_outcome.remaining_acceleration_budget
            dp_exact = self._acceleration_solver.execute(
                scenario.stages, rem_exact, record_trace=record_trace
            )
            exact_outcome = JointPlanOutcome(
                strategy="exacta",
                feasible=True,
                joint_budget=budget_total,
                audit_cost=exact_audit.total_cost,
                remaining_acceleration_budget=rem_exact,
                audit_selected_options=tuple(
                    opt.label for opt in exact_audit.selected_options
                ),
                acceleration_reduction=dp_exact.total_reduction,
                acceleration_cost=dp_exact.total_cost,
                accelerated_stages=dp_exact.accelerated_stages,
                base_duration=base_duration,
                final_duration=dp_exact.total_duration,
                total_cost_used=exact_audit.total_cost + dp_exact.total_cost,
                used_dp_last_row_lookup=False,
            )

        approx_outcome = self._build_approximate_outcome(
            scenario=scenario,
            budget_total=budget_total,
            base_duration=base_duration,
            audit_result=greedy_audit,
            dp_exact=dp_exact,
            record_trace=record_trace,
        )

        max_coverage_d = max(
            (len(universe.intersection(opt.covered_risks)) for opt in options),
            default=0,
        )
        harmonic_bound_d = sum(1.0 / i for i in range(1, max_coverage_d + 1))

        if exact_audit.feasible and greedy_audit.feasible:
            audit_cost_excess: int | None = greedy_audit.total_cost - exact_audit.total_cost
        else:
            audit_cost_excess = None

        if exact_outcome.feasible and approx_outcome.feasible:
            reduction_loss: int | None = (
                exact_outcome.acceleration_reduction - approx_outcome.acceleration_reduction
            )
            duration_penalty: int | None = (
                approx_outcome.final_duration - exact_outcome.final_duration
            )
        else:
            reduction_loss = None
            duration_penalty = None

        max_audit_bound = (
            round(harmonic_bound_d * exact_audit.total_cost, 6)
            if exact_audit.feasible
            else None
        )
        dp_budget_computed = (
            exact_outcome.remaining_acceleration_budget if dp_exact is not None else 0
        )

        # Aplicar las 3 reglas de la sustentación sobre la partición de B
        exact_outcome = self._aplicar_reglas_particion(
            scenario=scenario,
            options=options,
            budget_total=budget_total,
            base_duration=base_duration,
            exact_outcome=exact_outcome,
            approx_outcome=approx_outcome,
            record_trace=record_trace,
        )

        elapsed_ms = round((perf_counter() - start_time) * 1000, 6)

        self._logger.info(
            "Presupuesto conjunto B=%d: exacto=(a*=%d, red=%d), aprox=(a_voraz=%d, red=%d, perdida=%s)",
            budget_total,
            exact_outcome.audit_cost,
            exact_outcome.acceleration_reduction,
            approx_outcome.audit_cost,
            approx_outcome.acceleration_reduction,
            reduction_loss,
        )
        return JointBudgetResult(
            scenario=scenario.source_name or "escenario",
            joint_budget=budget_total,
            exact=exact_outcome,
            approximate=approx_outcome,
            audit_cost_excess=audit_cost_excess,
            reduction_loss=reduction_loss,
            duration_penalty=duration_penalty,
            harmonic_bound_H_d=round(harmonic_bound_d, 6),
            max_audit_cost_upper_bound=max_audit_bound,
            dp_table_budget_computed=dp_budget_computed,
            execution_time_ms=elapsed_ms,
        )

    def _aplicar_reglas_particion(
        self,
        *,
        scenario: AccelerationScenario,
        options: Sequence[WeightedAuditOption],
        budget_total: int,
        base_duration: int,
        exact_outcome: JointPlanOutcome,
        approx_outcome: JointPlanOutcome,
        record_trace: bool,
    ) -> JointPlanOutcome:
        mejor = exact_outcome

        # Regla 2: guardar dos costos de auditoría (exacto y voraz), acelerar con lo que sobra de B
        # en cada uno y quedarse con el de menor duración.
        if approx_outcome.feasible and (
            not mejor.feasible or approx_outcome.final_duration < mejor.final_duration
        ):
            mejor = approx_outcome

        if not mejor.feasible:
            return mejor

        # Regla 3: partir las etapas en dos mitades, acelerar cada mitad con el presupuesto
        # sobrante después de auditar y comparar si mejora la duración.
        rem_budget = mejor.remaining_acceleration_budget
        mid = len(scenario.stages) // 2
        if mid > 0 and mid < len(scenario.stages):
            mitad_1 = scenario.stages[:mid]
            mitad_2 = scenario.stages[mid:]
            dp_m1 = self._acceleration_solver.execute(mitad_1, rem_budget, record_trace=record_trace)
            dp_m2 = self._acceleration_solver.execute(mitad_2, rem_budget, record_trace=record_trace)
            mejor_mitad = dp_m1 if dp_m1.total_reduction >= dp_m2.total_reduction else dp_m2
            duracion_mitad = base_duration - mejor_mitad.total_reduction
            if duracion_mitad < mejor.final_duration:
                mejor = JointPlanOutcome(
                    strategy=mejor.strategy,
                    feasible=True,
                    joint_budget=budget_total,
                    audit_cost=mejor.audit_cost,
                    remaining_acceleration_budget=rem_budget,
                    audit_selected_options=mejor.audit_selected_options,
                    acceleration_reduction=mejor_mitad.total_reduction,
                    acceleration_cost=mejor_mitad.total_cost,
                    accelerated_stages=mejor_mitad.accelerated_stages,
                    base_duration=base_duration,
                    final_duration=duracion_mitad,
                    total_cost_used=mejor.audit_cost + mejor_mitad.total_cost,
                    used_dp_last_row_lookup=False,
                )

        # Regla 1: con el plan ya armado, probar cambiar una etapa acelerada por otra
        # (si baja la duración) o una interacción auditada por otra (manteniendo cobertura).
        aceleradas = set(mejor.accelerated_stages)
        stage_map = {s.name: s for s in scenario.stages}
        costo_acel_actual = mejor.acceleration_cost
        for s_out_name in list(aceleradas):
            s_out = stage_map[s_out_name]
            for s_in in scenario.stages:
                if s_in.name in aceleradas:
                    continue
                nuevo_costo = costo_acel_actual - s_out.cost + s_in.cost
                if nuevo_costo <= rem_budget and s_in.reduction > s_out.reduction:
                    nueva_red = mejor.acceleration_reduction - s_out.reduction + s_in.reduction
                    nueva_dur = base_duration - nueva_red
                    if nueva_dur < mejor.final_duration:
                        nuevas_etapas = tuple(sorted((aceleradas - {s_out_name}) | {s_in.name}))
                        mejor = JointPlanOutcome(
                            strategy=mejor.strategy,
                            feasible=True,
                            joint_budget=budget_total,
                            audit_cost=mejor.audit_cost,
                            remaining_acceleration_budget=rem_budget,
                            audit_selected_options=mejor.audit_selected_options,
                            acceleration_reduction=nueva_red,
                            acceleration_cost=nuevo_costo,
                            accelerated_stages=nuevas_etapas,
                            base_duration=base_duration,
                            final_duration=nueva_dur,
                            total_cost_used=mejor.audit_cost + nuevo_costo,
                            used_dp_last_row_lookup=False,
                        )
                        aceleradas = set(nuevas_etapas)
                        costo_acel_actual = nuevo_costo
                        break

        return mejor

    @staticmethod
    def _build_exact_outcome(
        *,
        scenario: AccelerationScenario,
        budget_total: int,
        base_duration: int,
        audit_result: WeightedAuditResult,
        record_trace: bool,
    ) -> JointPlanOutcome:
        del scenario, record_trace
        if not audit_result.feasible:
            return JointPlanOutcome(
                strategy="exacta",
                feasible=False,
                joint_budget=budget_total,
                audit_cost=0,
                remaining_acceleration_budget=0,
                audit_selected_options=(),
                acceleration_reduction=0,
                acceleration_cost=None,
                accelerated_stages=(),
                base_duration=base_duration,
                final_duration=base_duration,
                total_cost_used=None,
                infeasibility_reason="El universo de riesgos no es cubrible por las variaciones disponibles",
            )
        if audit_result.total_cost > budget_total:
            return JointPlanOutcome(
                strategy="exacta",
                feasible=False,
                joint_budget=budget_total,
                audit_cost=audit_result.total_cost,
                remaining_acceleration_budget=budget_total - audit_result.total_cost,
                audit_selected_options=tuple(
                    opt.label for opt in audit_result.selected_options
                ),
                acceleration_reduction=0,
                acceleration_cost=None,
                accelerated_stages=(),
                base_duration=base_duration,
                final_duration=base_duration,
                total_cost_used=None,
                infeasibility_reason=(
                    f"Costo mínimo de auditoría ({audit_result.total_cost}) supera presupuesto conjunto ({budget_total})"
                ),
            )
        return JointPlanOutcome(
            strategy="exacta",
            feasible=True,
            joint_budget=budget_total,
            audit_cost=audit_result.total_cost,
            remaining_acceleration_budget=budget_total - audit_result.total_cost,
            audit_selected_options=tuple(
                opt.label for opt in audit_result.selected_options
            ),
            acceleration_reduction=0,
            acceleration_cost=0,
            accelerated_stages=(),
            base_duration=base_duration,
            final_duration=base_duration,
            total_cost_used=audit_result.total_cost,
        )

    def _build_approximate_outcome(
        self,
        *,
        scenario: AccelerationScenario,
        budget_total: int,
        base_duration: int,
        audit_result: WeightedAuditResult,
        dp_exact: AccelerationResult | None,
        record_trace: bool,
    ) -> JointPlanOutcome:
        if not audit_result.feasible:
            return JointPlanOutcome(
                strategy="aproximada",
                feasible=False,
                joint_budget=budget_total,
                audit_cost=0,
                remaining_acceleration_budget=0,
                audit_selected_options=(),
                acceleration_reduction=0,
                acceleration_cost=None,
                accelerated_stages=(),
                base_duration=base_duration,
                final_duration=base_duration,
                total_cost_used=None,
                infeasibility_reason="El algoritmo voraz no pudo cubrir todas las categorías de riesgo",
            )

        if audit_result.total_cost > budget_total:
            return JointPlanOutcome(
                strategy="aproximada",
                feasible=False,
                joint_budget=budget_total,
                audit_cost=audit_result.total_cost,
                remaining_acceleration_budget=budget_total - audit_result.total_cost,
                audit_selected_options=tuple(
                    opt.label for opt in audit_result.selected_options
                ),
                acceleration_reduction=0,
                acceleration_cost=None,
                accelerated_stages=(),
                base_duration=base_duration,
                final_duration=base_duration,
                total_cost_used=None,
                infeasibility_reason=(
                    f"Costo voraz de auditoría ({audit_result.total_cost}) supera presupuesto conjunto ({budget_total})"
                ),
            )

        rem_approx = budget_total - audit_result.total_cost
        labels = tuple(opt.label for opt in audit_result.selected_options)

        if dp_exact is not None and 0 <= rem_approx < len(dp_exact.dp_last_row):
            reduction = dp_exact.dp_last_row[rem_approx]
            same_budget = rem_approx == (len(dp_exact.dp_last_row) - 1)
            acc_cost = dp_exact.total_cost if same_budget else None
            acc_stages = dp_exact.accelerated_stages if same_budget else ()
            total_used = (
                audit_result.total_cost + dp_exact.total_cost if same_budget else None
            )
            return JointPlanOutcome(
                strategy="aproximada",
                feasible=True,
                joint_budget=budget_total,
                audit_cost=audit_result.total_cost,
                remaining_acceleration_budget=rem_approx,
                audit_selected_options=labels,
                acceleration_reduction=reduction,
                acceleration_cost=acc_cost,
                accelerated_stages=acc_stages,
                base_duration=base_duration,
                final_duration=base_duration - reduction,
                total_cost_used=total_used,
                used_dp_last_row_lookup=True,
            )

        dp_fallback = self._acceleration_solver.execute(
            scenario.stages, rem_approx, record_trace=record_trace
        )
        return JointPlanOutcome(
            strategy="aproximada",
            feasible=True,
            joint_budget=budget_total,
            audit_cost=audit_result.total_cost,
            remaining_acceleration_budget=rem_approx,
            audit_selected_options=labels,
            acceleration_reduction=dp_fallback.total_reduction,
            acceleration_cost=dp_fallback.total_cost,
            accelerated_stages=dp_fallback.accelerated_stages,
            base_duration=base_duration,
            final_duration=dp_fallback.total_duration,
            total_cost_used=audit_result.total_cost + dp_fallback.total_cost,
            used_dp_last_row_lookup=False,
        )
