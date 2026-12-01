"""Pruebas unitarias de invariantes e inmutabilidad del dominio."""

from dataclasses import FrozenInstanceError

import pytest

from ruta_optima.domain.acceleration_scenario import AccelerationScenario
from ruta_optima.domain.audit_variation import AuditVariation
from ruta_optima.domain.flow_edge import FlowEdge
from ruta_optima.domain.risk_category import RiskCategory
from ruta_optima.domain.stage import Stage


def test_stage_valid_creation_and_immutability() -> None:
    variation = AuditVariation(id="parcial", cost=3, covered_risks=["R01", "R02"])
    stage = Stage(
        name="E01",
        duration=10,
        cost=0,
        reduction=10,
        complete_audit_risks=["R01", "R02", "R03"],
        audit_variations=[variation],
    )

    assert stage.name == "E01"
    assert isinstance(stage.complete_audit_risks, frozenset)
    assert isinstance(stage.audit_variations, tuple)
    assert stage.complete_audit_risks == frozenset({"R01", "R02", "R03"})

    with pytest.raises(FrozenInstanceError):
        stage.cost = 5  # type: ignore[misc]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "duration": 10, "cost": 2, "reduction": 1},
        {"name": "E1", "duration": -1, "cost": 2, "reduction": 0},
        {"name": "E1", "duration": 10, "cost": -1, "reduction": 1},
        {"name": "E1", "duration": 10, "cost": 2, "reduction": -1},
        {"name": "E1", "duration": 5, "cost": 2, "reduction": 6},
        {"name": "E1", "duration": True, "cost": 2, "reduction": 1},
        {"name": "E1", "duration": 5, "cost": False, "reduction": 1},
        {"name": "E1", "duration": 5, "cost": 2, "reduction": True},
    ],
)
def test_stage_rejects_invalid_invariants(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Stage(**kwargs)  # type: ignore[arg-type]


def test_stage_and_variation_reject_string_as_risk_collection() -> None:
    with pytest.raises(TypeError):
        Stage("E1", 10, 2, 1, complete_audit_risks="R01")  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        AuditVariation("parcial", 3, covered_risks="R01")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"id": "", "name": "sesgo", "importance": 3},
        {"id": "R01", "name": "", "importance": 3},
        {"id": "R01", "name": "sesgo", "importance": -1},
        {"id": "R01", "name": "sesgo", "importance": True},
    ],
)
def test_risk_category_validation(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        RiskCategory(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"id": "", "cost": 4},
        {"id": "completa", "cost": -2},
        {"id": "completa", "cost": False},
    ],
)
def test_audit_variation_validation(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        AuditVariation(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("source", "target"),
    [
        ("", "E02"),
        ("E01", ""),
        ("E01", "E01"),
    ],
)
def test_flow_edge_validation(source: str, target: str) -> None:
    with pytest.raises(ValueError):
        FlowEdge(source, target)


def test_scenario_validation_and_derived_properties() -> None:
    s1 = Stage("E01", 10, 3, 2, frozenset({"R01"}))
    s2 = Stage("E02", 12, 4, 3, frozenset({"R02"}))
    r1 = RiskCategory("R01", "sesgo", 4)
    r2 = RiskCategory("R02", "privacidad", 5)

    scenario = AccelerationScenario(
        stages=[s1, s2],  # type: ignore[arg-type]
        budget=10,
        joint_budget=15,
        flow=[FlowEdge("E01", "E02")],  # type: ignore[arg-type]
        risk_categories=[r1, r2],  # type: ignore[arg-type]
        source_name="test.json",
    )

    assert scenario.risk_universe == frozenset({"R01", "R02"})
    assert scenario.audit_interactions == {
        "E01": frozenset({"R01"}),
        "E02": frozenset({"R02"}),
    }

    with pytest.raises(ValueError, match="budget"):
        AccelerationScenario(stages=(s1,), budget=-1)
    with pytest.raises(ValueError, match="budget"):
        AccelerationScenario(stages=(s1,), budget=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="joint_budget"):
        AccelerationScenario(stages=(s1,), budget=5, joint_budget=-1)
    with pytest.raises(ValueError, match="joint_budget"):
        AccelerationScenario(stages=(s1,), budget=5, joint_budget=False)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="duplicate stage"):
        AccelerationScenario(stages=(s1, Stage("E01", 5, 1, 1)), budget=5)
    with pytest.raises(ValueError, match="duplicate risk"):
        AccelerationScenario(stages=(s1,), budget=5, risk_categories=(r1, RiskCategory("R01", "dup", 1)))
    with pytest.raises(ValueError, match="unknown stage"):
        AccelerationScenario(stages=(s1, s2), budget=5, flow=(FlowEdge("E01", "E99"),))
