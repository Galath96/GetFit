"""Consumer plan choices and strict exercise-level recording models."""

from datetime import date, datetime, timedelta
from random import Random
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from getfit.catalog import BY_ID
from getfit.domain import FrozenModel, UserProfile, WorkoutPlan
from getfit.optimization.constraints import validate
from getfit.optimization.construction import choose_days, construct
from getfit.optimization.problem import OptimizationProblem
from getfit.presentation import describe
from getfit.services import generate


def today():
    return datetime.now(ZoneInfo("Europe/Chisinau")).date()


def scheduled_date(starts_on: str, week: int, weekday: int) -> date:
    start = date.fromisoformat(starts_on)
    return start + timedelta(days=(week - 1) * 7 + (weekday - start.weekday()) % 7)


def current_week(starts_on: str) -> int:
    return max(0, (today() - date.fromisoformat(starts_on)).days // 7 + 1)


def exercise_signature(plan: WorkoutPlan):
    return tuple((d.weekday, tuple(sorted(i.exercise_id for i in d.items))) for d in plan.days)


def generate_choices(profile_data: dict, seed: int) -> list[dict]:
    profile = UserProfile.model_validate(profile_data)
    original = OptimizationProblem(profile)
    schedule = choose_days(original, Random(seed))
    fixed = profile.model_copy(
        update={"availability": tuple(a for a in profile.availability if a.weekday in schedule)}
    )
    problem = OptimizationProblem(fixed)
    raw = generate(fixed.model_dump(mode="json"), "all", {"evaluation_budget": 60}, seed)
    choices, signatures = [], set()
    rng = Random(seed + 1)
    for result in raw:
        plan = WorkoutPlan.model_validate(result["best_plan"]) if result["best_plan"] else None
        if plan is None or exercise_signature(plan) in signatures:
            plan = None
            for _ in range(100):
                candidate = construct(problem, rng)
                if not validate(candidate, problem) and exercise_signature(candidate) not in signatures:
                    plan = candidate
                    break
        if plan is None or validate(plan, original):
            raise ValueError(
                "Nu putem construi trei variante distincte cu limitele actuale. Revizuiește profilul."
            )
        signatures.add(exercise_signature(plan))
        choices.append(
            {
                "variant_id": str(len(choices)),
                "source": result["algorithm_name"],
                "plan": plan.model_dump(mode="json"),
                "days": describe(plan),
            }
        )
    return choices


def choices_for_run(run):
    rows = []
    for index, raw in enumerate(run.results):
        plan = raw.get("plan") or raw.get("best_plan")
        if plan:
            rows.append(
                {
                    "variant_id": str(index),
                    "source": raw.get("source", raw.get("algorithm_name")),
                    "plan": plan,
                    "days": raw.get("days") or describe(WorkoutPlan.model_validate(plan)),
                }
            )
    return rows


class LoggedSet(FrozenModel):
    repetitions: Annotated[int, Field(ge=1, le=100)] | None = None
    duration_seconds: Annotated[int, Field(ge=1, le=600)] | None = None
    load_kg: Annotated[float, Field(ge=0, le=500)] | None = None

    @model_validator(mode="after")
    def coherent(self):
        if (self.repetitions is None) == (self.duration_seconds is None):
            raise ValueError("Înregistrează repetări sau secunde.")
        return self


class ExerciseLog(FrozenModel):
    exercise_id: str
    skipped: bool = False
    difficulty: Annotated[int, Field(ge=1, le=10)] | None = None
    sets: tuple[LoggedSet, ...] = Field(default=(), max_length=10)
    notes: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def coherent(self):
        if self.skipped and self.sets:
            raise ValueError("Un exercițiu omis nu poate avea serii efectuate.")
        if not self.skipped and (not self.sets or self.difficulty is None):
            raise ValueError("Completează seriile și dificultatea sau marchează exercițiul ca omis.")
        ex = BY_ID.get(self.exercise_id)
        if ex is None or any((s.duration_seconds is not None) != ex.timed for s in self.sets):
            raise ValueError("Exercițiul sau unitatea de măsură nu este corectă.")
        if ex and not ex.equipment and any(s.load_kg not in (None, 0) for s in self.sets):
            raise ValueError("Exercițiul fără echipament nu folosește o greutate externă.")
        return self


class WorkoutInput(FrozenModel):
    performed_on: date
    duration_minutes: Annotated[int, Field(ge=1, le=300)]
    weight_kg: Annotated[float, Field(ge=30, le=250)] | None = None
    notes: str = Field(default="", max_length=1000)
    exercises: tuple[ExerciseLog, ...] = Field(min_length=2, max_length=8)


class ReviewInput(FrozenModel):
    satisfaction: Annotated[int, Field(ge=1, le=5)]
    workload: str
    time_fit: bool
    notes: str = Field(default="", max_length=1000)
    replace_ids: tuple[str, ...] = Field(default=(), max_length=8)

    @model_validator(mode="after")
    def coherent(self):
        if self.workload not in ("easy", "right", "hard"):
            raise ValueError("Alege cum ai simțit volumul de antrenament.")
        if len(set(self.replace_ids)) != len(self.replace_ids):
            raise ValueError("Exercițiu repetat în cererea de înlocuire.")
        return self
