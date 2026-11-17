"""Tabu Search cu memorie de stări inverse, expirare și aspirație."""

from getfit.catalog import BY_ID
from getfit.domain import WorkoutPlan, canonical
from getfit.optimization.base import BaseOptimizer, Search
from getfit.optimization.construction import neighbor

ABSENT = ("ABSENT",)


def states(plan: WorkoutPlan) -> dict:
    result = {}
    for day in plan.days:
        families = [BY_ID[i.exercise_id].family for i in day.items]
        for item in day.items:
            result[(day.weekday, BY_ID[item.exercise_id].family)] = (
                item.exercise_id,
                item.sets,
                item.repetitions,
                item.duration_seconds,
                item.rest_seconds,
            )
        for a in families:
            for b in families:
                if a != b:
                    result[("order", day.weekday, a, b)] = (families.index(a) < families.index(b),)
    return result


def transition(old: WorkoutPlan, new: WorkoutPlan) -> tuple[set, set]:
    before, after = states(old), states(new)
    changed = [
        key for key in before.keys() | after.keys() if before.get(key, ABSENT) != after.get(key, ABSENT)
    ]
    return ({(k, before.get(k, ABSENT)) for k in changed}, {(k, after.get(k, ABSENT)) for k in changed})


class TabuMemory:
    def __init__(self, tenure: int):
        self.tenure = tenure
        self.expiry = {}

    def remember(self, attributes: set, iteration: int) -> None:
        self.expiry = {a: expiry for a, expiry in self.expiry.items() if expiry > iteration}
        for attribute in attributes:
            self.expiry[attribute] = iteration + self.tenure + 1

    def forbidden(self, attributes: set, iteration: int) -> bool:
        return any(self.expiry.get(a, -1) > iteration for a in attributes)


def aspiration(valid: bool, candidate_score: float, best_score: float | None) -> bool:
    return valid and (best_score is None or candidate_score > best_score)


class TabuSearchOptimizer(BaseOptimizer):
    name = "TS"

    def run(self, search: Search) -> None:
        current, _ = search.initial()
        memory = TabuMemory(search.config.tabu_tenure)
        iteration = stagnant = 0
        while (
            search.available
            and iteration < search.config.max_iterations
            and stagnant < search.config.max_stagnant_iterations
        ):
            iteration += 1
            previous_best = search.best_score.total if search.best_score else None
            selected = None
            for _ in range(
                min(search.config.neighborhood_size, search.config.evaluation_budget - search.count)
            ):
                candidate = neighbor(current, search.problem, search.rng)
                old_best = search.best_score.total if search.best_score else None
                score = search.evaluate(candidate)
                removed, added = transition(current, candidate)
                if memory.forbidden(added, iteration) and not aspiration(
                    not score.violations, score.total, old_best
                ):
                    continue
                key = (-score.total, canonical(candidate))
                if selected is None or key < selected[0]:
                    selected = (key, candidate, removed)
            if selected:
                _, current, removed = selected
                memory.remember(removed, iteration)
            best = search.best_score.total if search.best_score else None
            stagnant = (
                0 if best is not None and (previous_best is None or best > previous_best) else stagnant + 1
            )
        if search.available:
            search.stop_reason = (
                "stagnation" if stagnant >= search.config.max_stagnant_iterations else "max_iterations"
            )
