"""Modele validate, fără dependențe de web sau de baza de date."""

import hashlib
import json
from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)


class Goal(StrEnum):
    STRENGTH = "strength"
    HYPERTROPHY = "hypertrophy"
    GENERAL = "general"
    WEIGHT = "weight"


class Environment(StrEnum):
    GYM = "gym"
    HOME = "home"
    BODYWEIGHT = "bodyweight"


DAYS = ("Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică")
GOALS = {
    "strength": "Forță",
    "hypertrophy": "Masă musculară",
    "general": "Condiție fizică",
    "weight": "Controlul greutății",
}
ENVIRONMENTS = {"gym": "Sală de forță", "home": "Acasă cu echipament", "bodyweight": "Acasă fără echipament"}
LEVELS = {1: "Începător", 2: "Intermediar", 3: "Avansat"}
MUSCLES = {
    "chest": "Piept",
    "back": "Spate",
    "shoulders": "Umeri",
    "quads": "Cvadricepși",
    "posterior": "Lanț posterior",
    "biceps": "Biceps",
    "triceps": "Triceps",
    "core": "Trunchi",
}
EQUIPMENT = {
    "dumbbells": "Gantere",
    "band": "Bandă elastică",
    "bench": "Bancă",
    "barbell": "Halteră și discuri",
    "rack": "Rack",
    "cable": "Cablu",
    "pullup": "Bară de tracțiuni",
    "machine": "Aparate de sală",
}
LIMITATIONS = {
    "no_jumps": "Fără sărituri",
    "no_impact": "Fără impact",
    "no_wrists": "Fără sprijin pe încheieturi",
    "no_overhead": "Fără mișcări deasupra capului",
    "no_deep_knee": "Fără flexie profundă a genunchilor",
    "no_axial": "Fără încărcare axială",
}
COMPONENTS = {
    "goal_match": "Obiectiv",
    "muscle_balance": "Echilibru muscular",
    "volume_match": "Volum",
    "exercise_variety": "Varietate",
    "time_utilization": "Utilizarea timpului",
    "recovery_quality": "Recuperare",
    "preference_match": "Preferințe",
    "level_match": "Nivel",
}
SET_CAPS = {1: 18, 2: 24, 3: 28}
DEFAULT_WEIGHTS = (0.20, 0.15, 0.15, 0.10, 0.10, 0.15, 0.10, 0.05)


class Availability(FrozenModel):
    weekday: Annotated[int, Field(ge=0, le=6)]
    minutes: Annotated[int, Field(ge=15, le=120)] = 45


class UserProfile(FrozenModel):
    age: Annotated[int, Field(ge=18, le=80)] = 25
    sex: Literal["unspecified", "female", "male"] = "unspecified"
    weight_kg: Annotated[float, Field(ge=30, le=250)] | None = None
    height_cm: Annotated[float, Field(ge=120, le=230)] = 175
    goal: Goal = Goal.GENERAL
    level: Annotated[int, Field(ge=1, le=3)] = 1
    frequency: Annotated[int, Field(ge=1, le=6)] = 3
    availability: tuple[Availability, ...] = (
        Availability(weekday=0),
        Availability(weekday=2),
        Availability(weekday=4),
    )
    environment: Environment = Environment.BODYWEIGHT
    equipment: frozenset[str] = frozenset()
    priorities: frozenset[str] = frozenset()
    preferred: frozenset[str] = frozenset()
    excluded: frozenset[str] = frozenset()
    limitations: frozenset[str] = frozenset()
    risk_flag: bool = False
    limitation_notes: Annotated[str, Field(max_length=1000)] = ""

    @model_validator(mode="after")
    def coherent(self) -> "UserProfile":
        if len({d.weekday for d in self.availability}) != len(self.availability):
            raise ValueError("Zilele disponibile trebuie să fie distincte.")
        if self.frequency > len(self.availability):
            raise ValueError("Frecvența depășește numărul zilelor disponibile.")
        if self.preferred & self.excluded:
            raise ValueError("Un exercițiu nu poate fi preferat și exclus simultan.")
        if not self.priorities <= MUSCLES.keys() or len(self.priorities) > 3:
            raise ValueError("Alege cel mult trei grupe musculare cunoscute.")
        if not self.equipment <= EQUIPMENT.keys() or not self.limitations <= LIMITATIONS.keys():
            raise ValueError("Echipament sau limitare necunoscută.")
        if self.environment == Environment.BODYWEIGHT and self.equipment:
            raise ValueError("Mediul fără echipament nu permite obiecte externe.")
        if self.environment == Environment.HOME and not self.equipment <= {
            "dumbbells",
            "band",
            "bench",
            "pullup",
        }:
            raise ValueError("Echipamentul selectat necesită mediul sală.")
        return self


class Exercise(FrozenModel):
    id: str
    family: str
    name: str
    muscle: str
    secondary: tuple[tuple[str, float], ...] = ()
    level: Annotated[int, Field(ge=1, le=3)] = 1
    equipment: frozenset[str] = frozenset()
    environments: frozenset[Environment] = frozenset(Environment)
    contraindications: frozenset[str] = frozenset()
    timed: bool = False
    compound: bool = False
    per_side: bool = False
    seconds_per_rep: int = 3
    setup_seconds: int = 15
    instructions: str
    image: str | None = None
    video: str | None = None
    source: str = "Catalog educativ redactat pentru GetFit; fără validare clinică."


class WorkoutItem(FrozenModel):
    exercise_id: str
    sets: Annotated[int, Field(ge=1, le=4)]
    repetitions: Annotated[int, Field(ge=1, le=30)] | None = None
    duration_seconds: Annotated[int, Field(ge=1, le=120)] | None = None
    rest_seconds: Annotated[int, Field(ge=0, le=180)]

    @model_validator(mode="after")
    def exclusive(self) -> "WorkoutItem":
        if (self.repetitions is None) == (self.duration_seconds is None):
            raise ValueError("Specifică repetări sau secunde, nu ambele.")
        return self


class WarmupBlock(FrozenModel):
    id: str
    name: str
    seconds: int
    instructions: str


class WorkoutDay(FrozenModel):
    weekday: Annotated[int, Field(ge=0, le=6)]
    items: tuple[WorkoutItem, ...]
    warmup: tuple[WarmupBlock, ...]


class WorkoutPlan(FrozenModel):
    schema_version: Literal[1] = 1
    days: tuple[WorkoutDay, ...]


class Weights(FrozenModel):
    values: tuple[float, ...] = DEFAULT_WEIGHTS

    @model_validator(mode="after")
    def normalized(self) -> "Weights":
        if (
            len(self.values) != len(COMPONENTS)
            or any(v < 0 for v in self.values)
            or abs(sum(self.values) - 1) > 1e-9
        ):
            raise ValueError("Sunt necesare 8 ponderi nenegative cu suma 1.")
        return self


class AlgorithmConfig(FrozenModel):
    evaluation_budget: Annotated[int, Field(ge=1, le=10000)] = 250
    initial_temperature: Annotated[float, Field(gt=0)] = 20
    min_temperature: Annotated[float, Field(gt=0)] = 0.000001
    cooling_rate: Annotated[float, Field(gt=0, lt=1)] = 0.995
    max_iterations: Annotated[int, Field(ge=1)] = 10000
    tabu_tenure: Annotated[int, Field(ge=1)] = 15
    neighborhood_size: Annotated[int, Field(ge=1, le=100)] = 20
    max_stagnant_iterations: Annotated[int, Field(ge=1)] = 10000
    ants: Annotated[int, Field(ge=1, le=100)] = 10
    alpha: Annotated[float, Field(ge=0, le=10)] = 1
    beta: Annotated[float, Field(gt=0, le=10)] = 2
    evaporation_rate: Annotated[float, Field(gt=0, lt=1)] = 0.2
    deposit_q: Annotated[float, Field(gt=0, le=100)] = 1

    @model_validator(mode="after")
    def temperatures(self) -> "AlgorithmConfig":
        if self.initial_temperature <= self.min_temperature:
            raise ValueError("Temperatura inițială trebuie să depășească temperatura minimă.")
        return self


class Violation(FrozenModel):
    code: str
    message: str
    severity: float = 1
    weekday: int | None = None


class Score(FrozenModel):
    total: float
    components: dict[str, float]
    contributions: dict[str, float]
    violations: tuple[Violation, ...]
    volumes: dict[str, float]
    targets: dict[str, float]


class HistoryPoint(FrozenModel):
    evaluation: int
    current_score: float
    best_score: float | None
    violations: int


class OptimizationResult(FrozenModel):
    algorithm_name: str
    status: Literal["completed", "infeasible", "no_feasible_found"]
    best_plan: WorkoutPlan | None
    best_score: float | None
    score_components: Score | None
    execution_time: float
    peak_memory: int
    rss_baseline_bytes: int
    rss_final_bytes: int
    objective_evaluations: int
    convergence_history: tuple[HistoryPoint, ...]
    seed: int
    configuration: AlgorithmConfig
    weights: Weights
    problem_fingerprint: str
    stop_reason: str
    diagnostics: tuple[str, ...] = ()


class ProgressInput(FrozenModel):
    performed_on: date
    duration_minutes: Annotated[int, Field(ge=1, le=300)]
    weight_kg: Annotated[float, Field(ge=30, le=250)] | None = None
    effort: Annotated[int, Field(ge=1, le=10)] = 5
    notes: Annotated[str, Field(max_length=1000)] = ""


def canonical(value: BaseModel | dict) -> str:
    """JSON stabil inclusiv pentru mulțimi, independent de PYTHONHASHSEED."""
    raw = value.model_dump(mode="python") if isinstance(value, BaseModel) else value

    def ordered(obj):
        if isinstance(obj, dict):
            return {k: ordered(v) for k, v in sorted(obj.items())}
        if isinstance(obj, (list, tuple)):
            return [ordered(v) for v in obj]
        if isinstance(obj, (set, frozenset)):
            return sorted(ordered(v) for v in obj)
        if isinstance(obj, date):
            return obj.isoformat()
        return obj

    return json.dumps(
        ordered(raw), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def fingerprint(value: BaseModel | dict) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()
