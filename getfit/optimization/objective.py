"""Scor multicriterial unic; fiecare componentă rămâne explicabilă."""

from collections import defaultdict
from statistics import mean

from getfit.catalog import BY_ID
from getfit.domain import COMPONENTS, MUSCLES, Score, WorkoutPlan
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem, goal_affinity, session_seconds, weight_mapping


def clip(value: float) -> float:
    return min(1.0, max(0.0, value))


def evaluate(plan: WorkoutPlan, problem: OptimizationProblem) -> Score:
    errors = validate(plan, problem)
    profile = problem.profile
    volumes = dict.fromkeys(MUSCLES, 0.0)
    daily = defaultdict(lambda: dict.fromkeys(MUSCLES, 0.0))
    items = [i for d in plan.days for i in d.items if i.exercise_id in BY_ID]
    for day in plan.days:
        for item in day.items:
            ex = BY_ID.get(item.exercise_id)
            if ex is None:
                continue
            for group, coefficient in ((ex.muscle, 1), *ex.secondary):
                volumes[group] += item.sets * coefficient
                daily[day.weekday][group] += item.sets * coefficient
    total_volume = sum(volumes.values())
    targets = problem.targets
    total_target = sum(targets.values())
    set_count = sum(i.sets for i in items)
    goal = sum(goal_affinity(BY_ID[i.exercise_id], profile.goal) * i.sets for i in items) / max(1, set_count)
    balance = (
        clip(1 - 0.5 * sum(abs(volumes[m] / total_volume - targets[m] / total_target) for m in MUSCLES))
        if total_volume and total_target
        else 0
    )
    distribution = 1 - mean(clip(abs(volumes[m] - targets[m]) / max(targets[m], 1)) for m in MUSCLES)
    variety = len({BY_ID[i.exercise_id].family for i in items}) / max(1, len(items))
    utilization = (
        mean(
            clip(session_seconds(d) / problem.budgets.get(d.weekday, 1))
            if all(i.exercise_id in BY_ID for i in d.items)
            else 0
            for d in plan.days
        )
        if plan.days
        else 0
    )
    recovery_costs = []
    for muscle in MUSCLES:
        days = sorted(d for d, volume in daily.items() if volume[muscle] >= 2)
        if len(days) > 1:
            for a, b in zip(days, days[1:] + days[:1]):
                hours = 24 * ((b - a) % 7)
                recovery_costs.append(max(0, (48 - hours) / 48))
    preferences = profile.preferred & {e.id for e in problem.exercises}
    preference = len(preferences & {i.exercise_id for i in items}) / len(preferences) if preferences else 1.0
    level = sum((1 - abs(profile.level - BY_ID[i.exercise_id].level) / 2) * i.sets for i in items) / max(
        1, set_count
    )
    values = (
        goal,
        balance,
        distribution,
        variety,
        utilization,
        1 - mean(recovery_costs) if recovery_costs else 1,
        preference,
        level,
    )
    components = dict(zip(COMPONENTS, values, strict=True))
    weights = weight_mapping(problem.weights)
    contributions = {key: 100 * weights[key] * value for key, value in components.items()}
    return Score(
        total=sum(contributions.values()) - 1000 * sum(e.severity for e in errors),
        components=components,
        contributions=contributions,
        violations=errors,
        volumes=volumes,
        targets=targets,
    )
