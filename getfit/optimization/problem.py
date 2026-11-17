"""Problema, prescripțiile discrete și calculele comune."""

from dataclasses import dataclass
from functools import cached_property, lru_cache

from getfit.catalog import BY_ID, CATALOG, CATALOG_VERSION, eligible, warmup_for
from getfit.domain import (
    COMPONENTS,
    MUSCLES,
    SET_CAPS,
    AlgorithmConfig,
    Exercise,
    Goal,
    UserProfile,
    Weights,
    WorkoutDay,
    WorkoutItem,
    fingerprint,
)

GOAL_RULES = {
    Goal.STRENGTH: ((4, 6, 8), 120, 0.30),
    Goal.HYPERTROPHY: ((8, 10, 12), 90, 0.40),
    Goal.GENERAL: ((10, 12, 15), 60, 0.45),
    Goal.WEIGHT: ((10, 12, 15), 60, 0.45),
}


@lru_cache(maxsize=4096)
def options(exercise: Exercise, profile: UserProfile) -> tuple[WorkoutItem, ...]:
    reps, rest, _ = GOAL_RULES[profile.goal]
    cap = 3 if profile.level == 1 or profile.goal in (Goal.GENERAL, Goal.WEIGHT) else 4
    return tuple(
        WorkoutItem(
            exercise_id=exercise.id,
            sets=s,
            repetitions=None if exercise.timed else r,
            duration_seconds=r if exercise.timed else None,
            rest_seconds=45 if exercise.timed else rest,
        )
        for s in range(2, cap + 1)
        for r in ((20, 30, 40) if exercise.timed else reps)
    )


@lru_cache(maxsize=8192)
def item_seconds(item: WorkoutItem) -> int:
    ex = BY_ID[item.exercise_id]
    work = (
        item.duration_seconds if item.duration_seconds is not None else item.repetitions * ex.seconds_per_rep
    )
    return (
        item.sets * work * (2 if ex.per_side else 1) + (item.sets - 1) * item.rest_seconds + ex.setup_seconds
    )


def session_seconds(day: WorkoutDay) -> int:
    return (
        sum(w.seconds for w in day.warmup)
        + sum(item_seconds(i) for i in day.items)
        + 30 * max(0, len(day.items) - 1)
    )


def item_order(item: WorkoutItem) -> int:
    ex = BY_ID[item.exercise_id]
    return 2 if ex.timed and ex.muscle == "core" else (0 if ex.compound else 1)


def make_day(
    weekday: int, items: tuple[WorkoutItem, ...] | list[WorkoutItem], profile: UserProfile
) -> WorkoutDay:
    ordered = tuple(sorted(items, key=item_order))
    return WorkoutDay(weekday=weekday, items=ordered, warmup=warmup_for(ordered, profile))


def goal_affinity(ex: Exercise, goal: Goal) -> float:
    """Euristică educativă explicită, comună tuturor algoritmilor."""
    if ex.timed:
        return 0.55 if goal == Goal.STRENGTH else (0.75 if goal == Goal.HYPERTROPHY else 0.9)
    if goal == Goal.STRENGTH:
        return 1.0 if ex.compound and ex.equipment else 0.85 if ex.compound else 0.65
    if goal == Goal.HYPERTROPHY:
        return 1.0 if ex.equipment else 0.8
    return 1.0 if ex.compound else 0.85


@dataclass(frozen=True)
class OptimizationProblem:
    profile: UserProfile
    weights: Weights = Weights()

    @cached_property
    def exercises(self) -> tuple[Exercise, ...]:
        return tuple(e for e in CATALOG if eligible(e, self.profile))

    @cached_property
    def budgets(self) -> dict[int, int]:
        return {a.weekday: a.minutes * 60 for a in self.profile.availability}

    @cached_property
    def targets(self) -> dict[str, float]:
        minutes = sum(
            sorted((a.minutes for a in self.profile.availability), reverse=True)[: self.profile.frequency]
        )
        raw = {m: 2 if m in self.profile.priorities else 1 for m in MUSCLES}
        total = min(
            max(0, minutes - 5 * self.profile.frequency)
            * GOAL_RULES[self.profile.goal][2]
            * {1: 0.8, 2: 1, 3: 1.1}[self.profile.level],
            self.profile.frequency * SET_CAPS[self.profile.level] * 1.5,
        )
        return {m: total * raw[m] / sum(raw.values()) for m in MUSCLES}

    @cached_property
    def fingerprint(self) -> str:
        return fingerprint(
            {
                "profile": self.profile.model_dump(mode="python"),
                "weights": self.weights.model_dump(),
                "catalog": [e.model_dump(mode="python") for e in CATALOG],
                "catalog_version": CATALOG_VERSION,
                "score_version": "1",
            }
        )

    def preflight(self) -> tuple[str, ...]:
        if self.profile.risk_flag:
            return (
                "Generarea este oprită pentru riscuri declarate. Consultă un medic sau antrenor calificat.",
            )
        unknown = (self.profile.preferred | self.profile.excluded) - BY_ID.keys()
        if unknown:
            return ("Preferințele conțin exerciții necunoscute: " + ", ".join(sorted(unknown)),)
        cheapest = {}
        for e in self.exercises:
            candidate = min(options(e, self.profile), key=item_seconds)
            if e.family not in cheapest or item_seconds(candidate) < item_seconds(cheapest[e.family]):
                cheapest[e.family] = candidate
        minimum = sorted(cheapest.values(), key=item_seconds)[:2]
        if len(minimum) < 2:
            return (
                "Nu există două familii de exerciții eligibile. Revizuiește echipamentul sau excluderile.",
            )
        usable = sum(
            session_seconds(make_day(day, minimum, self.profile)) <= budget
            for day, budget in self.budgets.items()
        )
        if usable < self.profile.frequency:
            return (
                f"Sunt necesare {self.profile.frequency} zile, dar numai {usable} permit o sesiune minimă.",
            )
        return ()


def weight_mapping(weights: Weights) -> dict[str, float]:
    return dict(zip(COMPONENTS, weights.values, strict=True))


def config_for_budget(budget: int) -> AlgorithmConfig:
    return AlgorithmConfig(evaluation_budget=budget)
