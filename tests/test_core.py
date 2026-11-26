"""Vérificări ale restricțiilor și ale componentelor matematice."""

from random import Random

import pytest
from pydantic import ValidationError

from getfit.catalog import BY_ID, CATALOG, RETIRED, WARMUPS, eligible
from getfit.domain import Availability, UserProfile, Weights, WorkoutItem, WorkoutPlan, canonical, fingerprint
from getfit.optimization.constraints import validate
from getfit.optimization.construction import OPERATORS, construct, neighbor, repair
from getfit.optimization.objective import evaluate
from getfit.optimization.problem import OptimizationProblem, item_seconds, make_day, session_seconds


def test_catalog_integrity():
    assert len(CATALOG) == 47
    assert len(BY_ID) == len(CATALOG) + len(RETIRED) == 74
    assert len(WARMUPS) == 16
    for exercise in CATALOG:
        assert exercise.instructions and exercise.source
        assert exercise.image == f"exercises/{exercise.id}.jpg"
        assert exercise.video == f"exercises/{exercise.id}.mp4"
        assert all(0 <= coefficient <= 0.5 for _, coefficient in exercise.secondary)


@pytest.mark.parametrize(
    "data",
    [
        {"frequency": 4},
        {"age": 17},
        {"weight_kg": float("nan")},
        {"priorities": ["unknown"]},
        {"equipment": ["dumbbells"]},
        {"preferred": ["plank"], "excluded": ["plank"]},
        {"availability": [{"weekday": 1}, {"weekday": 1}, {"weekday": 2}]},
    ],
)
def test_profile_rejects_conflicts(data):
    with pytest.raises(ValidationError):
        UserProfile(**data)


@pytest.mark.parametrize(
    "weights", [(1,), (-0.1, 0.25, 0.2, 0.15, 0.15, 0.15, 0.1, 0.1), (float("nan"),) * 8, (0.1,) * 8]
)
def test_invalid_weights(weights):
    with pytest.raises(ValidationError):
        Weights(values=weights)


def test_time_includes_both_sides_and_only_between_set_rests():
    item = WorkoutItem(exercise_id="self_curl", sets=3, repetitions=10, rest_seconds=60)
    assert item_seconds(item) == 3 * 10 * 3 * 2 + 2 * 60 + 15
    day = make_day(
        0,
        [item, WorkoutItem(exercise_id="plank", sets=2, duration_seconds=20, rest_seconds=45)],
        UserProfile(),
    )
    assert session_seconds(day) == 300 + 315 + 100 + 30


def test_exclusive_representation():
    with pytest.raises(ValidationError):
        WorkoutItem(exercise_id="plank", sets=2, repetitions=10, duration_seconds=20, rest_seconds=45)


def test_preflight_risk_and_no_candidates(problem):
    risk = OptimizationProblem(problem.profile.model_copy(update={"risk_flag": True}))
    assert "riscuri" in risk.preflight()[0]
    excluded = OptimizationProblem(problem.profile.model_copy(update={"excluded": frozenset(BY_ID)}))
    assert excluded.preflight()


@pytest.mark.parametrize(
    "environment,equipment",
    [
        ("bodyweight", []),
        ("home", ["dumbbells", "band"]),
        ("gym", ["dumbbells", "barbell", "rack", "bench", "machine", "cable"]),
    ],
)
def test_construct_valid_all_environments(environment, equipment):
    profile = UserProfile(environment=environment, equipment=equipment)
    problem = OptimizationProblem(profile)
    assert not problem.preflight()
    for seed in range(4):
        plan = construct(problem, Random(seed))
        assert not validate(plan, problem)
        assert len(plan.days) == profile.frequency


def test_constraints_exclusion_duplicates_time_and_unknown(problem):
    plan = construct(problem, Random(7))
    day = plan.days[0]
    duplicate = plan.model_copy(
        update={"days": (day.model_copy(update={"items": (*day.items, day.items[0])}), *plan.days[1:])}
    )
    assert "duplicate_family" in {v.code for v in validate(duplicate, problem)}
    restrictive = OptimizationProblem(
        problem.profile.model_copy(update={"excluded": frozenset({day.items[0].exercise_id})})
    )
    assert "ineligible" in {v.code for v in validate(plan, restrictive)}
    short = OptimizationProblem(
        problem.profile.model_copy(
            update={"availability": tuple(Availability(weekday=d.weekday, minutes=15) for d in plan.days)}
        )
    )
    assert "time" in {v.code for v in validate(plan, short)}
    missing = day.items[0].model_copy(update={"exercise_id": "missing"})
    unknown = WorkoutPlan(days=(day.model_copy(update={"items": (missing,)}),))
    score = evaluate(unknown, problem)
    assert "unknown_exercise" in {v.code for v in score.violations}
    assert score.total < 0


def test_score_explained_and_bounded(problem):
    score = evaluate(construct(problem, Random(5)), problem)
    assert not score.violations
    assert all(0 <= value <= 1 for value in score.components.values())
    assert 0 <= score.total <= 100
    assert score.total == pytest.approx(sum(score.contributions.values()))
    assert evaluate(WorkoutPlan(days=()), problem).total < -900


def test_score_components_calculated_by_hand():
    profile = UserProfile(
        frequency=1, availability=(Availability(weekday=0, minutes=30),), preferred=["plank"]
    )
    items = [
        WorkoutItem(exercise_id="wall_pushup", sets=2, repetitions=10, rest_seconds=60),
        WorkoutItem(exercise_id="plank", sets=2, duration_seconds=20, rest_seconds=45),
    ]
    plan = WorkoutPlan(days=(make_day(0, items, profile),))
    score = evaluate(plan, OptimizationProblem(profile))
    assert not score.violations
    assert score.volumes["chest"] == 2
    assert score.volumes["triceps"] == 1
    assert score.volumes["core"] == 2
    assert score.targets["chest"] == pytest.approx(1.125)
    expected = {
        "goal_match": 0.95,
        "muscle_balance": 0.375,
        "volume_match": 1 / 6,
        "exercise_variety": 1,
        "time_utilization": 565 / 1800,
        "recovery_quality": 1,
        "preference_match": 1,
        "level_match": 1,
    }
    assert score.components == pytest.approx(expected)
    # 19 + 5.625 + 2.5 + 10 + 3.1388889 + 15 + 10 + 5.
    assert score.total == pytest.approx(70.26388888888889)


def test_recovery_wraps_sunday_to_monday():
    profile = UserProfile(frequency=2, availability=(Availability(weekday=0), Availability(weekday=6)))
    items = [
        WorkoutItem(exercise_id="wall_pushup", sets=2, repetitions=10, rest_seconds=60),
        WorkoutItem(exercise_id="plank", sets=2, duration_seconds=20, rest_seconds=45),
    ]
    plan = WorkoutPlan(days=(make_day(0, items, profile), make_day(6, items, profile)))
    assert evaluate(plan, OptimizationProblem(profile)).components["recovery_quality"] == pytest.approx(0.75)


@pytest.mark.parametrize("operator", OPERATORS)
def test_neighbor_operators_do_not_mutate_source(problem, operator):
    plan = construct(problem, Random(12))
    before, profile_before = canonical(plan), canonical(problem.profile)
    candidate = neighbor(plan, problem, Random(2), operation=operator)
    assert canonical(plan) == before
    assert canonical(problem.profile) == profile_before
    assert not validate(candidate, problem)


def test_repair_removes_incompatible_and_fixes_duplicate(problem):
    plan = construct(problem, Random(1))
    corrupt = WorkoutPlan(days=(plan.days[0], plan.days[0]))
    fixed = repair(corrupt, problem, Random(3))
    assert not validate(fixed, problem)
    assert len(corrupt.days) == 2


def test_serialization_and_fingerprints(problem):
    plan = construct(problem, Random(2))
    assert WorkoutPlan.model_validate_json(plan.model_dump_json()) == plan
    assert fingerprint(UserProfile(equipment=[], preferred=["plank", "wall_pushup"])) == fingerprint(
        UserProfile(equipment=[], preferred=["wall_pushup", "plank"])
    )
    assert problem.fingerprint == OptimizationProblem(UserProfile()).fingerprint


def test_limitations_and_gear():
    profile = UserProfile(limitations=["no_wrists", "no_overhead"])
    assert not eligible(BY_ID["wall_pushup"], profile)
    assert not eligible(BY_ID["db_curl"], profile)
    assert eligible(BY_ID["plank"], profile)
