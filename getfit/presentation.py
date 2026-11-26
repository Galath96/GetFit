"""Snapshot-uri descriptive și grafice SVG construite exclusiv din date reale."""

from html import escape

from getfit.catalog import BY_ID, RETIRED
from getfit.domain import COMPONENTS, DAYS, MUSCLES, OptimizationResult, WorkoutPlan
from getfit.optimization.problem import session_seconds

COLORS = {"SA": "#7c6dfa", "TS": "#22b8a0", "ACO": "#f2a65a"}


def describe(plan: WorkoutPlan) -> list[dict]:
    return [
        {
            "weekday": d.weekday,
            "name": DAYS[d.weekday],
            "minutes": round(session_seconds(d) / 60, 1),
            "warmup": [w.model_dump() for w in d.warmup],
            "muscles": list(dict.fromkeys(MUSCLES[BY_ID[i.exercise_id].muscle] for i in d.items)),
            "items": [
                {
                    **i.model_dump(),
                    "name": BY_ID[i.exercise_id].name,
                    "muscle": MUSCLES[BY_ID[i.exercise_id].muscle],
                    "instructions": BY_ID[i.exercise_id].instructions,
                    "per_side": BY_ID[i.exercise_id].per_side,
                    "video": BY_ID[i.exercise_id].video,
                    "image": BY_ID[i.exercise_id].image,
                    "retired": i.exercise_id in RETIRED,
                }
                for i in d.items
            ],
        }
        for d in plan.days
    ]


def result_view(raw: dict) -> dict:
    result = OptimizationResult.model_validate(raw)
    return {
        **raw,
        "days": describe(result.best_plan) if result.best_plan else [],
        "component_labels": COMPONENTS,
    }


def convergence_svg(results: list[dict]) -> str:
    points = [
        p["best_score"] for r in results for p in r["convergence_history"] if p["best_score"] is not None
    ]
    if not points:
        return ""
    low, high = max(0, min(points) - 3), min(100, max(points) + 3)
    high = max(low + 1, high)
    maximum = max(r["objective_evaluations"] for r in results)
    chunks = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 250" role="img" aria-label="Evoluția celui mai bun scor în funcție de evaluări">'
    ]
    for n in range(5):
        y = 20 + 45 * n
        value = high - (high - low) * n / 4
        chunks.append(
            f'<path d="M48 {y} H720" stroke="#293144"/><text x="5" y="{y + 4}" fill="#9aa7bc" font-size="12">{value:.0f}</text>'
        )
    for r in results:
        coordinates = " ".join(
            f"{48 + 672 * p['evaluation'] / max(1, maximum):.1f},{200 - 180 * (p['best_score'] - low) / (high - low):.1f}"
            for p in r["convergence_history"]
            if p["best_score"] is not None
        )
        color = COLORS[r["algorithm_name"]]
        chunks.append(f'<polyline points="{coordinates}" fill="none" stroke="{color}" stroke-width="2.5"/>')
    chunks.append(
        f'<text x="48" y="230" fill="#9aa7bc" font-size="12">0</text><text x="620" y="230" fill="#9aa7bc" font-size="12">{maximum} evaluări</text></svg>'
    )
    return "".join(chunks)


def weight_svg(entries: list[dict]) -> str:
    values = [
        (entry["performed_on"], entry["weight_kg"]) for entry in entries if entry.get("weight_kg") is not None
    ]
    if not values:
        return ""
    values.sort()
    low = min(v for _, v in values) - 1
    high = max(v for _, v in values) + 1
    # Datele egale rămân măsurători distincte, fără interpolare fictivă.
    coords = [
        (50 + i * 620 / max(1, len(values) - 1), 180 - 140 * (v - low) / (high - low))
        for i, (_, v) in enumerate(values)
    ]
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    circles = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#101422"><title>{escape(d)}: {v} kg</title></circle>'
        for (x, y), (d, v) in zip(coords, values, strict=True)
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 225" role="img" aria-label="Măsurători reale ale greutății"><polyline points="{points}" stroke="#477f90" fill="none" stroke-width="2"/>{circles}<text x="20" y="215" fill="#555b6b" font-size="12">{escape(values[0][0])}</text><text x="560" y="215" fill="#555b6b" font-size="12">{escape(values[-1][0])}</text></svg>'
