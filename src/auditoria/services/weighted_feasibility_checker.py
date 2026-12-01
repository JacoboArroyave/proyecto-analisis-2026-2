"""Servicio de validación de factibilidad y agrupación para cobertura ponderada."""

from collections.abc import Iterable, Sequence

from auditoria.domain.weighted_audit_option import WeightedAuditOption


class WeightedFeasibilityChecker:
    """Normaliza opciones de variación al universo y verifica cobertura global en O(n * r)."""

    @staticmethod
    def group_by_stage(
        universe: Iterable[str],
        options: Sequence[WeightedAuditOption],
    ) -> dict[str, tuple[WeightedAuditOption, ...]]:
        """Proyecta cada variación al universo y agrupa opciones únicas por etapa."""
        universe_set = (
            universe if isinstance(universe, frozenset) else frozenset(universe)
        )
        grouped: dict[str, list[WeightedAuditOption]] = {}
        seen_keys: set[tuple[str, str]] = set()

        for option in options:
            key = (option.stage_id, option.variation_id)
            if key in seen_keys:
                raise ValueError(
                    f"duplicate audit variation '{option.variation_id}' for stage '{option.stage_id}'"
                )
            seen_keys.add(key)

            normalized = WeightedAuditOption(
                stage_id=option.stage_id,
                variation_id=option.variation_id,
                cost=option.cost,
                covered_risks=universe_set.intersection(option.covered_risks),
            )
            grouped.setdefault(option.stage_id, []).append(normalized)

        return {stage_id: tuple(opts) for stage_id, opts in grouped.items()}

    @staticmethod
    def check(
        universe: Iterable[str],
        options: Sequence[WeightedAuditOption],
    ) -> tuple[bool, frozenset[str]]:
        """Verifica en O(n * r) si la unión de variaciones disponibles cubre todo el universo."""
        universe_set = (
            universe if isinstance(universe, frozenset) else frozenset(universe)
        )
        if not universe_set:
            return True, frozenset()

        union_total: set[str] = set()
        for option in options:
            union_total.update(universe_set.intersection(option.covered_risks))

        uncovered = universe_set - union_total
        return len(uncovered) == 0, uncovered
