"""Servicio de validación de factibilidad y normalización en O(n * r)."""

from collections.abc import Iterable, Mapping


class FeasibilityChecker:
    """Valida cobertura global y filtra interacciones respecto al universo."""

    @staticmethod
    def normalize(
        universe: Iterable[str],
        interactions: Mapping[str, Iterable[str]],
    ) -> dict[str, frozenset[str]]:
        """Proyecta cada interacción al universo de categorías de riesgo."""
        universe_set = (
            universe if isinstance(universe, frozenset) else frozenset(universe)
        )
        return {
            name: universe_set.intersection(risks)
            for name, risks in interactions.items()
        }

    @staticmethod
    def check(
        universe: Iterable[str],
        interactions: Mapping[str, Iterable[str]],
    ) -> tuple[bool, frozenset[str]]:
        """Verifica en O(n * r) si la unión de interacciones cubre todo el universo."""
        universe_set = (
            universe if isinstance(universe, frozenset) else frozenset(universe)
        )
        if not universe_set:
            return True, frozenset()

        union_total: set[str] = set()
        for risks in interactions.values():
            union_total.update(universe_set.intersection(risks))

        uncovered = universe_set - union_total
        return len(uncovered) == 0, uncovered
