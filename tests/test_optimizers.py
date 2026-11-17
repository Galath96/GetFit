"""Teste mecanistice ale celor trei implementări independente."""

import math

import pytest

from getfit.domain import AlgorithmConfig, OptimizationResult, UserProfile, canonical
from getfit.optimization.ant_colony import Pheromones, probabilities
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem
from getfit.optimization.simulated_annealing import accepts
from getfit.optimization.tabu_search import ABSENT, TabuMemory, aspiration
from getfit.services import OPTIMIZERS, generate


@pytest.mark.parametrize("name", OPTIMIZERS)
def test_independent_algorithms_valid_reproducible_budget_and_history(problem, name):
    before = canonical(problem.profile)
    config = AlgorithmConfig(evaluation_budget=7)
    a = OPTIMIZERS[name]().optimize(problem, config, 42)
    b = OPTIMIZERS[name]().optimize(problem, config, 42)
    assert a.status == b.status == "completed"
    assert a.best_plan == b.best_plan
    assert a.best_score == b.best_score
    assert a.convergence_history == b.convergence_history
    assert not validate(a.best_plan, problem)
    assert a.objective_evaluations == 7
    assert len(a.convergence_history) == 7
    best = [h.best_score for h in a.convergence_history if h.best_score is not None]
    assert best == sorted(best)
    assert a.peak_memory > 0 and a.execution_time > 0
    assert canonical(problem.profile) == before
    assert OptimizationResult.model_validate_json(a.model_dump_json()) == a


@pytest.mark.parametrize("name", OPTIMIZERS)
def test_single_evaluation_budget(problem, name):
    result = OPTIMIZERS[name]().optimize(problem, AlgorithmConfig(evaluation_budget=1), 1)
    assert result.objective_evaluations == 1


@pytest.mark.parametrize("name", OPTIMIZERS)
@pytest.mark.parametrize(
    "environment,equipment",
    [("home", ["dumbbells", "band"]), ("gym", ["dumbbells", "barbell", "rack", "bench", "machine", "cable"])],
)
def test_optimizers_with_equipment(name, environment, equipment):
    problem = OptimizationProblem(
        UserProfile(environment=environment, equipment=equipment, excluded=["plank"], preferred=["db_curl"])
    )
    result = OPTIMIZERS[name]().optimize(problem, AlgorithmConfig(evaluation_budget=2), 12)
    assert result.status == "completed"
    assert not validate(result.best_plan, problem)
    assert all(item.exercise_id != "plank" for day in result.best_plan.days for item in day.items)


def test_sa_acceptance_probability():
    assert accepts(1, 2, 0.999)
    assert accepts(0, 2, 0.999)
    threshold = math.exp(-2 / 3)
    assert accepts(-2, 3, threshold - 0.01)
    assert not accepts(-2, 3, threshold + 0.01)


def test_tabu_expiry_and_absent_inverse():
    memory = TabuMemory(tenure=1)
    attribute = ((0, "pushup"), ABSENT)
    memory.remember({attribute}, iteration=4)
    assert memory.forbidden({attribute}, iteration=5)
    assert not memory.forbidden({attribute}, iteration=6)


def test_aspiration_requires_strict_valid_global_improvement():
    assert aspiration(True, 81, 80)
    assert aspiration(True, 10, None)
    assert not aspiration(True, 80, 80)
    assert not aspiration(False, 100, 80)


def test_pheromones_evaporate_unused_and_better_deposits_more():
    pheromones = Pheromones()
    pheromones.values = {("unused",): 2}
    pheromones.update(0.2, [([("low",)], 0.21), ([("high",)], 0.91)])
    assert pheromones.get(("unused",)) == pytest.approx(1.6)
    assert pheromones.get(("new",)) == pytest.approx(0.8)
    assert pheromones.get(("high",)) > pheromones.get(("low",))
    for _ in range(100):
        pheromones.update(0.9, [([("high",)], 100)])
    assert pheromones.get(("high",)) == 10
    assert pheromones.get(("unused",)) >= 0.01


def test_aco_probabilities_and_overflow_stability():
    assert probabilities([1, 2], [1, 1], 1, 1) == pytest.approx([1 / 3, 2 / 3])
    p = probabilities([1e100, 1e101], [1e100, 1e100], 10, 10)
    assert sum(p) == pytest.approx(1)
    assert p[1] > p[0]


def test_same_result_schema_and_no_cross_algorithm_seeding():
    rows = generate(UserProfile().model_dump(mode="json"), "all", {"evaluation_budget": 2}, 7)
    assert [r["algorithm_name"] for r in rows] == ["SA", "TS", "ACO"]
    assert len({r["problem_fingerprint"] for r in rows}) == 1
    assert all(set(r) == set(rows[0]) for r in rows)


def test_infeasibility_has_no_fake_plan():
    result = generate(UserProfile(risk_flag=True).model_dump(mode="json"), "SA", {"evaluation_budget": 2}, 7)[
        0
    ]
    assert result["status"] == "infeasible"
    assert result["best_plan"] is None and result["best_score"] is None
    assert result["objective_evaluations"] == 0
