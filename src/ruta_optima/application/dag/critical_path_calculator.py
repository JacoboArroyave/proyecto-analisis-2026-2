"""Cálculo de orden topológico y ruta crítica en un DAG en O(n + m)."""

from collections import deque
from collections.abc import Sequence

from ruta_optima.domain.dag_critical_path import DagCriticalPath
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.stage import Stage


class DagCriticalPathCalculator:
    """Calcula orden topológico (Kahn) y ruta más larga por programación dinámica."""

    @staticmethod
    def build_adjacency(
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
    ) -> tuple[dict[str, Stage], dict[str, list[str]], dict[str, list[str]], dict[str, int]]:
        """Construye mapas de etapas, sucesores, predecesores y grados de entrada."""
        stage_map: dict[str, Stage] = {}
        for stage in stages:
            if stage.name in stage_map:
                raise ValueError(f"duplicate stage name in DAG: {stage.name}")
            stage_map[stage.name] = stage

        successors: dict[str, list[str]] = {name: [] for name in stage_map}
        predecessors: dict[str, list[str]] = {name: [] for name in stage_map}
        in_degree: dict[str, int] = {name: 0 for name in stage_map}
        seen_edges: set[tuple[str, str]] = set()

        for edge in flow:
            if edge.source not in stage_map or edge.target not in stage_map:
                raise ValueError(
                    f"flow edge {edge.source} -> {edge.target} references unknown stage"
                )
            pair = (edge.source, edge.target)
            if pair in seen_edges:
                continue
            seen_edges.add(pair)
            successors[edge.source].append(edge.target)
            predecessors[edge.target].append(edge.source)
            in_degree[edge.target] += 1

        return stage_map, successors, predecessors, in_degree

    @classmethod
    def topological_sort(
        cls,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
    ) -> tuple[str, ...]:
        """Retorna un orden topológico válido en O(n + m) o falla si hay ciclos."""
        if not stages:
            if flow:
                raise ValueError("flow cannot contain edges when stages is empty")
            return ()

        stage_map, successors, _, in_degree = cls.build_adjacency(stages, flow)
        queue: deque[str] = deque(
            name for name in stage_map if in_degree[name] == 0
        )
        order: list[str] = []

        while queue:
            current = queue.popleft()
            order.append(current)
            for nxt in successors[current]:
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    queue.append(nxt)

        if len(order) != len(stage_map):
            raise ValueError("flow graph contains at least one cycle (not a DAG)")

        return tuple(order)

    @classmethod
    def compute(
        cls,
        stages: Sequence[Stage],
        flow: Sequence[FlowEdge],
        accelerated: frozenset[str] = frozenset(),
    ) -> DagCriticalPath:
        """Calcula makespan y ruta crítica sobre orden topológico en O(n + m)."""
        if not stages:
            if flow:
                raise ValueError("flow cannot contain edges when stages is empty")
            return DagCriticalPath(
                makespan=0,
                critical_path=(),
                topological_order=(),
                earliest_finish=(),
            )

        stage_map, successors, predecessors, in_degree = cls.build_adjacency(
            stages, flow
        )
        queue: deque[str] = deque(
            name for name in stage_map if in_degree[name] == 0
        )
        order: list[str] = []

        while queue:
            current = queue.popleft()
            order.append(current)
            for nxt in successors[current]:
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    queue.append(nxt)

        if len(order) != len(stage_map):
            raise ValueError("flow graph contains at least one cycle (not a DAG)")

        ef: dict[str, int] = {}
        parent: dict[str, str | None] = {}
        makespan = -1
        end_node: str | None = None

        for name in order:
            stage = stage_map[name]
            duration = (
                stage.duration - stage.reduction
                if name in accelerated
                else stage.duration
            )
            best_pred: str | None = None
            best_pred_ef = 0
            for pred in predecessors[name]:
                pred_ef = ef[pred]
                if pred_ef > best_pred_ef or best_pred is None:
                    best_pred_ef = pred_ef
                    best_pred = pred

            current_ef = best_pred_ef + duration
            ef[name] = current_ef
            parent[name] = best_pred

            if current_ef > makespan:
                makespan = current_ef
                end_node = name

        critical_path: list[str] = []
        cursor = end_node
        while cursor is not None:
            critical_path.append(cursor)
            cursor = parent[cursor]
        critical_path.reverse()

        return DagCriticalPath(
            makespan=max(0, makespan),
            critical_path=tuple(critical_path),
            topological_order=tuple(order),
            earliest_finish=tuple((name, ef[name]) for name in order),
        )
