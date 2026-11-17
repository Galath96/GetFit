"""Validarea obligatorie, folosită și la afișare, și în optimizare."""

from collections import Counter

from getfit.catalog import BY_ID, eligible, warmup_for
from getfit.domain import SET_CAPS, Violation, WorkoutPlan
from getfit.optimization.problem import OptimizationProblem, item_order, options, session_seconds


def validate(plan: WorkoutPlan, problem: OptimizationProblem) -> tuple[Violation, ...]:
    errors = []
    profile = problem.profile

    def error(code: str, message: str, day: int | None = None, severity: float = 1) -> None:
        errors.append(Violation(code=code, message=message, weekday=day, severity=severity))

    if profile.risk_flag:
        error("risk", "Generare oprită pentru riscuri declarate.")
    if len(plan.days) != profile.frequency:
        error(
            "frequency",
            "Număr incorect de zile.",
            severity=max(1, abs(len(plan.days) - profile.frequency) / profile.frequency),
        )
    seen_days = set()
    for day in plan.days:
        if day.weekday in seen_days:
            error("duplicate_day", "Zi duplicată.", day.weekday)
        seen_days.add(day.weekday)
        if day.weekday not in problem.budgets:
            error("unavailable_day", "Zi indisponibilă.", day.weekday)
        if not 2 <= len(day.items) <= 8:
            error("item_count", "O sesiune trebuie să aibă între 2 și 8 exerciții.", day.weekday)
        families = set()
        primary_volume = Counter()
        known = True
        for item in day.items:
            ex = BY_ID.get(item.exercise_id)
            if ex is None:
                known = False
                error("unknown_exercise", "Exercițiu inexistent.", day.weekday)
                continue
            if not eligible(ex, profile):
                error("ineligible", f"Exercițiu incompatibil: {ex.name}.", day.weekday)
            if ex.family in families:
                error("duplicate_family", f"Familie repetată: {ex.name}.", day.weekday)
            families.add(ex.family)
            primary_volume[ex.muscle] += item.sets
            if item not in options(ex, profile):
                error("prescription", "Prescripție nepermisă.", day.weekday)
        cap = SET_CAPS[profile.level]
        sets = sum(i.sets for i in day.items)
        if sets > cap:
            error("set_cap", "Prea multe serii în sesiune.", day.weekday, max(1, (sets - cap) / cap))
        for muscle, value in primary_volume.items():
            if value > 8:
                error("muscle_cap", f"Volum prea mare pentru {muscle}.", day.weekday, max(1, (value - 8) / 8))
        if known:
            expected = warmup_for(day.items, profile)
            if day.warmup != expected or sum(w.seconds for w in day.warmup) != 300:
                error("warmup", "Încălzire absentă sau incompatibilă.", day.weekday)
            if [item_order(i) for i in day.items] != sorted(item_order(i) for i in day.items):
                error("order", "Ordine incompatibilă a exercițiilor.", day.weekday)
            budget = problem.budgets.get(day.weekday, 0)
            seconds = session_seconds(day)
            if seconds > budget:
                error(
                    "time",
                    "Timpul disponibil este depășit.",
                    day.weekday,
                    max(1, (seconds - budget) / max(budget, 1)),
                )
    return tuple(errors)
