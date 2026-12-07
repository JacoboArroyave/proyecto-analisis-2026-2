"""Adaptador JSON unificado para escenarios del Subproyecto 3."""

import json
from pathlib import Path
from typing import Any

from ruta_optima.application.null_logger import NullLogger
from ruta_optima.application.ports.logger_port import LoggerPort
from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.audit_variation import AuditVariation
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.risk_category import RiskCategory
from ruta_optima.domain.stage import Stage


class JsonScenarioReader:
    """Adaptador que traduce JSON externo al modelo del dominio."""

    def __init__(self, logger: LoggerPort | None = None) -> None:
        self._logger: LoggerPort = logger if logger is not None else NullLogger()

    def read(self, source: Path) -> AccelerationScenario:
        self._logger.info("Leyendo escenario JSON: %s", source)
        with source.open(encoding="utf-8") as file:
            payload = json.load(file)

        if "stages" in payload:
            scenario = self._parse_simplified_schema(payload, source.name)
        elif "parametros" in payload and "etapas" in payload:
            scenario = self._parse_official_schema(payload, source.name)
        else:
            raise ValueError(
                "Formato JSON no reconocido: se esperaba ('parametros' y 'etapas') o ('stages' y 'budget')"
            )

        self._logger.info(
            "Escenario '%s' cargado: %d etapas, presupuesto_B=%d, presupuesto_conjunto=%s, riesgos=%d, aristas=%d",
            scenario.source_name,
            len(scenario.stages),
            scenario.budget,
            scenario.joint_budget,
            len(scenario.risk_categories),
            len(scenario.flow),
        )
        return scenario

    def _parse_simplified_schema(
        self, payload: dict[str, Any], source_name: str
    ) -> AccelerationScenario:
        stages = tuple(
            Stage(
                name=raw["name"],
                duration=raw["duration"],
                cost=raw["cost"],
                reduction=raw["reduction"],
                complete_audit_risks=frozenset(raw.get("complete_audit_risks", ())),
                audit_variations=tuple(
                    AuditVariation(
                        id=var["id"],
                        cost=var["cost"],
                        covered_risks=frozenset(var.get("covered_risks", ())),
                    )
                    for var in raw.get("audit_variations", ())
                ),
            )
            for raw in payload["stages"]
        )
        flow = tuple(
            FlowEdge(source=edge["source"], target=edge["target"])
            for edge in payload.get("flow", ())
        )
        risk_categories = tuple(
            RiskCategory(
                id=risk["id"],
                name=risk.get("name", risk.get("categoria", "")),
                importance=risk.get("importance", 1),
            )
            for risk in payload.get("risk_categories", ())
        )
        return AccelerationScenario(
            stages=stages,
            budget=payload["budget"],
            joint_budget=payload.get("joint_budget"),
            flow=flow,
            risk_categories=risk_categories,
            source_name=source_name,
        )

    def _parse_official_schema(
        self, payload: dict[str, Any], source_name: str
    ) -> AccelerationScenario:
        parameters = payload["parametros"]
        raw_stages = payload["etapas"]
        raw_risks = payload.get("categorias_riesgo", [])
        raw_flow = payload.get("flujo", [])

        expected_stages = parameters.get("numero_etapas")
        if expected_stages is not None and expected_stages != len(raw_stages):
            raise ValueError(
                f"Inconsistencia en numero_etapas: esperado {expected_stages}, encontrado {len(raw_stages)}"
            )

        expected_risks = parameters.get("numero_categorias_riesgo")
        if expected_risks is not None and expected_risks != len(raw_risks):
            raise ValueError(
                f"Inconsistencia en numero_categorias_riesgo: esperado {expected_risks}, encontrado {len(raw_risks)}"
            )

        stages = tuple(
            Stage(
                name=raw["id"],
                duration=raw["duracion_normal"],
                cost=raw["costo_aceleracion"],
                reduction=raw["reduccion_tiempo_si_acelera"],
                complete_audit_risks=frozenset(
                    raw.get("riesgos_cubiertos_auditoria_completa", ())
                ),
                audit_variations=tuple(
                    AuditVariation(
                        id=var["id"],
                        cost=var["costo"],
                        covered_risks=frozenset(var.get("riesgos_cubiertos", ())),
                    )
                    for var in raw.get("variaciones_auditoria", ())
                ),
            )
            for raw in raw_stages
        )
        risk_categories = tuple(
            RiskCategory(
                id=risk["id"],
                name=risk["categoria"],
                importance=risk.get("importancia", 1),
            )
            for risk in raw_risks
        )
        flow = tuple(
            FlowEdge(source=edge["origen"], target=edge["destino"])
            for edge in raw_flow
        )

        joint_budget = parameters.get("presupuesto_conjunto_aceleracion_y_auditoria")
        budget = (
            parameters["presupuesto_aceleracion_B"]
            if "presupuesto_aceleracion_B" in parameters or joint_budget is None
            else 0
        )

        return AccelerationScenario(
            stages=stages,
            budget=budget,
            joint_budget=joint_budget,
            flow=flow,
            risk_categories=risk_categories,
            source_name=source_name,
        )
