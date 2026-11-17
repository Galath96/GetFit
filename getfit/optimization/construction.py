"""Construcție, vecinătăți și reparare fără modificarea soluției sursă."""

from collections import Counter
from random import Random
from typing import Callable

from getfit.catalog import BY_ID, eligible
from getfit.domain import SET_CAPS, WorkoutDay, WorkoutItem, WorkoutPlan, canonical
from getfit.optimization.problem import (
    OptimizationProblem,
    goal_affinity,
    item_seconds,
    make_day,
    options,
    session_seconds,
)


def fits(items: list[WorkoutItem], day: int, problem: OptimizationProblem) -> bool:
    if len(items) > 8 or sum(i.sets for i in items) > SET_CAPS[problem.profile.level]:
        return False
    families = [BY_ID[i.exercise_id].family for i in items]
    if len(families) != len(set(families)):
        return False
    volume = Counter()
    for i in items:
        volume[BY_ID[i.exercise_id].muscle] += i.sets
    if any(v > 8 for v in volume.values()):
        return False
    return 300 + sum(item_seconds(i) for i in items) + 30 * max(0, len(items) - 1) <= problem.budgets.get(
        day, 0
    )


def feasible_options(items: list[WorkoutItem], day: int, problem: OptimizationProblem) -> list[WorkoutItem]:
    families = {BY_ID[i.exercise_id].family for i in items}
    sets = sum(i.sets for i in items)
    seconds = 300 + sum(item_seconds(i) for i in items) + 30 * len(items)
    volume = Counter()
    for item in items:
        volume[BY_ID[item.exercise_id].muscle] += item.sets
    if len(items) >= 8:
        return []
    result = []
    for ex in problem.exercises:
        if ex.family in families:
            continue
        for option in options(ex, problem.profile):
            if (
                sets + option.sets <= SET_CAPS[problem.profile.level]
                and volume[ex.muscle] + option.sets <= 8
                and seconds + item_seconds(option) <= problem.budgets[day]
            ):
                result.append(option)
    return result


def choice_scores(
    candidates: list[WorkoutItem], day: int, all_days: list[WorkoutDay], problem: OptimizationProblem
) -> list[float]:
    volumes = Counter()
    families = set()
    recent_groups = set()
    for d in all_days:
        for i in d.items:
            other = BY_ID[i.exercise_id]
            volumes[other.muscle] += i.sets
            for m, c in other.secondary:
                volumes[m] += i.sets * c
            families.add(other.family)
            gap = min((day - d.weekday) % 7, (d.weekday - day) % 7)
            if d.weekday != day and gap < 2:
                recent_groups.add(other.muscle)
    current = next((d for d in all_days if d.weekday == day), make_day(day, (), problem.profile))
    remaining = max(1, problem.budgets[day] - session_seconds(current))
    scores = []
    for option in candidates:
        ex = BY_ID[option.exercise_id]
        groups = ((ex.muscle, 1), *ex.secondary)
        deficit = sum(max(0, 1 - volumes[m] / max(problem.targets[m], 1)) * c for m, c in groups) / sum(
            c for _, c in groups
        )
        level = 1 - abs(problem.profile.level - ex.level) / 2
        fit = max(0, 1 - abs((item_seconds(option) + (30 if current.items else 0)) / remaining - 0.5))
        scores.append(
            1e-6
            + 0.25 * goal_affinity(ex, problem.profile.goal)
            + 0.25 * deficit
            + 0.15 * level
            + 0.15 * fit
            + 0.1 * (ex.family not in families)
            + 0.1 * (0.5 if ex.muscle in recent_groups else 1)
        )
    return scores


def choose_days(problem: OptimizationProblem, rng: Random, selector: Callable | None = None) -> list[int]:
    usable = []
    cheapest = {}
    for ex in problem.exercises:
        item = min(options(ex, problem.profile), key=item_seconds)
        if ex.family not in cheapest or item_seconds(item) < item_seconds(cheapest[ex.family]):
            cheapest[ex.family] = item
    minimum = sorted(cheapest.values(), key=item_seconds)[:2]
    for day in sorted(problem.budgets):
        if len(minimum) == 2 and fits(minimum, day, problem):
            usable.append(day)
    selected = []
    while usable and len(selected) < problem.profile.frequency:
        weights = [
            1e-6
            + 0.5 * problem.budgets[d] / max(problem.budgets.values())
            + 0.5 * min(1, min((min((d - p) % 7, (p - d) % 7) for p in selected), default=3) / 3)
            for d in usable
        ]
        day = selector(usable, weights) if selector else rng.choices(usable, weights=weights, k=1)[0]
        selected.append(day)
        usable.remove(day)
    return sorted(selected)


def construct(
    problem: OptimizationProblem,
    rng: Random,
    selector: Callable | None = None,
    day_selector: Callable | None = None,
) -> WorkoutPlan:
    """Construcție finită; selectorul ACO poate înlocui alegerea itemilor."""
    days = []
    for day in choose_days(problem, rng, day_selector):
        items = []
        while len(items) < 8:
            candidates = feasible_options(items, day, problem)
            # Nu consumăm timpul astfel încât să rămână o singură familie.
            if not items:
                cheapest = {}
                for c in candidates:
                    family = BY_ID[c.exercise_id].family
                    if family not in cheapest or item_seconds(c) < item_seconds(cheapest[family]):
                        cheapest[family] = c
                candidates = [
                    c
                    for c in candidates
                    if any(
                        BY_ID[c.exercise_id].family != family and fits([c, second], day, problem)
                        for family, second in cheapest.items()
                    )
                ]
            if not candidates:
                break
            partial_days = [*days, make_day(day, items, problem.profile)]
            scores = choice_scores(candidates, day, partial_days, problem)
            chosen = (
                selector(day, len(items), candidates, scores)
                if selector
                else rng.choices(candidates, weights=scores, k=1)[0]
            )
            items.append(chosen)
            if (
                len(items) >= 2
                and session_seconds(make_day(day, items, problem.profile)) >= 0.85 * problem.budgets[day]
            ):
                break
        days.append(make_day(day, items, problem.profile))
    return WorkoutPlan(days=tuple(days))


def repair(plan: WorkoutPlan, problem: OptimizationProblem, rng: Random) -> WorkoutPlan:
    """Reparare limitată: filtrează, micșorează, completează, fără relaxarea profilului."""
    days = []
    seen_days = set()
    requested_days = [d for d in plan.days if d.weekday in problem.budgets]
    for weekday in choose_days(problem, rng):
        if weekday not in {d.weekday for d in requested_days}:
            requested_days.append(make_day(weekday, (), problem.profile))
    for original in requested_days:
        if original.weekday in seen_days or len(days) >= problem.profile.frequency:
            continue
        seen_days.add(original.weekday)
        items = []
        for item in original.items[:8]:
            ex = BY_ID.get(item.exercise_id)
            if ex is None or not eligible(ex, problem.profile):
                continue
            allowed = options(ex, problem.profile)
            candidate = item if item in allowed else min(allowed, key=item_seconds)
            if not fits([*items, candidate], original.weekday, problem):
                candidate = min(allowed, key=item_seconds)
            if fits([*items, candidate], original.weekday, problem):
                items.append(candidate)
        for _ in range(2):
            if len(items) >= 2:
                break
            candidates = feasible_options(items, original.weekday, problem)
            if not candidates:
                if items:
                    items.clear()
                    continue
                break
            items.append(min(candidates, key=item_seconds))
        if len(items) < 2:
            cheapest = {}
            for ex in problem.exercises:
                option = min(options(ex, problem.profile), key=item_seconds)
                if ex.family not in cheapest or item_seconds(option) < item_seconds(cheapest[ex.family]):
                    cheapest[ex.family] = option
            minimum = sorted(cheapest.values(), key=item_seconds)[:2]
            if len(minimum) == 2 and fits(minimum, original.weekday, problem):
                items = minimum
        days.append(make_day(original.weekday, items, problem.profile))
    return WorkoutPlan(days=tuple(sorted(days, key=lambda d: d.weekday)))


OPERATORS = ("add", "remove", "replace", "move", "swap", "sets", "repetitions", "reorder", "day")


def neighbor(
    plan: WorkoutPlan, problem: OptimizationProblem, rng: Random, operation: str | None = None
) -> WorkoutPlan:
    for _ in range(30):
        op = operation or rng.choice(OPERATORS)
        if op not in OPERATORS:
            raise ValueError(f"Operator necunoscut: {op}")
        if not plan.days:
            return construct(problem, rng)
        days = list(plan.days)
        index = rng.randrange(len(days))
        day = days[index]
        items = list(day.items)
        if op == "add":
            candidates = feasible_options(items, day.weekday, problem)
            if candidates:
                items.append(rng.choice(candidates))
        elif op == "remove" and len(items) > 2:
            items.pop(rng.randrange(len(items)))
        elif op == "replace" and items:
            position = rng.randrange(len(items))
            candidates = feasible_options(items[:position] + items[position + 1 :], day.weekday, problem)
            if candidates:
                items[position] = rng.choice(candidates)
        elif op in ("sets", "repetitions") and items:
            position = rng.randrange(len(items))
            current = items[position]
            candidates = (
                [
                    c
                    for c in options(BY_ID[current.exercise_id], problem.profile)
                    if (c.repetitions, c.duration_seconds) == (current.repetitions, current.duration_seconds)
                ]
                if op == "sets"
                else [
                    c for c in options(BY_ID[current.exercise_id], problem.profile) if c.sets == current.sets
                ]
            )
            items[position] = rng.choice(candidates)
        elif op == "reorder" and len(items) > 1:
            a, b = rng.sample(range(len(items)), 2)
            items[a], items[b] = items[b], items[a]
        elif op in ("move", "swap") and items and len(days) > 1:
            second = rng.choice([i for i in range(len(days)) if i != index])
            other = list(days[second].items)
            if op == "move" and len(items) > 2:
                other.append(items.pop(rng.randrange(len(items))))
            elif op == "swap" and other:
                a, b = rng.randrange(len(items)), rng.randrange(len(other))
                items[a], other[b] = other[b], items[a]
            days[second] = make_day(days[second].weekday, other, problem.profile)
        elif op == "day":
            free = sorted(set(problem.budgets) - {d.weekday for d in days})
            if free:
                day = day.model_copy(update={"weekday": rng.choice(free)})
        days[index] = make_day(day.weekday, items, problem.profile)
        result = repair(WorkoutPlan(days=tuple(days)), problem, rng)
        if canonical(result) != canonical(plan):
            return result
    return plan
