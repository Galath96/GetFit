"""Calcule locale pentru aplicația de dispozitiv. Fără web, SQL sau trafic de rețea."""

import json
from copy import deepcopy
from datetime import date, timedelta
from statistics import mean

from pydantic import ValidationError
from replacements import replace_in_plan

from getfit.catalog import BY_ID, CATALOG, RETIRED
from getfit.consumer import ReviewInput, WorkoutInput, generate_choices
from getfit.domain import (
    DAYS,
    ENVIRONMENTS,
    EQUIPMENT,
    GOALS,
    LEVELS,
    LIMITATIONS,
    MUSCLES,
    UserProfile,
    WorkoutPlan,
    fingerprint,
)
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem, make_day, options
from getfit.presentation import describe


def week_number(program, today):
    return max(1, (date.fromisoformat(today) - date.fromisoformat(program["starts_on"])).days // 7 + 1)


def scheduled(program, week, weekday):
    start = date.fromisoformat(program["starts_on"])
    return start + timedelta(days=(week - 1) * 7 + (weekday - start.weekday()) % 7)


def evidence(program):
    return fingerprint({"logs": program["logs"], "reviews": program["reviews"]})


def proposal(program, profile, today, replace_ids=()):
    problem = OptimizationProblem(UserProfile.model_validate(profile))
    effective = max(week_number(program, today) + 1, max((r["week"] for r in program["logs"]), default=0) + 1)
    if effective > 8:
        raise ValueError("Programul este încheiat. Generează un program nou.")
    weeks = deepcopy(program["weeks"])
    changes = []
    future_ids = {
        i["exercise_id"] for w in weeks[effective - 1 :] for d in w["plan"]["days"] for i in d["items"]
    }
    if set(replace_ids) - future_ids:
        raise ValueError("Exercițiul nu există în săptămânile viitoare.")
    if replace_ids:
        names = {}
        for raw in weeks[effective - 1 :]:
            plan, replacements = replace_in_plan(
                WorkoutPlan.model_validate(raw["plan"]), set(replace_ids), problem
            )
            raw["plan"] = plan.model_dump(mode="json")
            raw["loads"] = {k: v for k, v in raw["loads"].items() if k.split(":", 1)[1] not in replace_ids}
            for original, other in replacements.items():
                names.setdefault(original, set()).update(other)
        changes = [
            {
                "exercise": BY_ID[e].name,
                "reason": "Ai cerut înlocuirea acestui exercițiu.",
                "before": BY_ID[e].name,
                "after": ", ".join(sorted(names[e])),
            }
            for e in replace_ids
        ]
    else:
        records = [r for r in program["logs"] if r["version"] == program["version"]]
        if len(records) < 3:
            raise ValueError(
                "Înregistrează cel puțin 3 antrenamente pe această versiune. Poți cere separat o înlocuire."
            )
        observations = {}
        for record in records[-12:]:
            for ex in record["data"]["exercises"]:
                if ex["skipped"]:
                    continue
                item = next(i for i in record["snapshot"]["items"] if i["exercise_id"] == ex["exercise_id"])
                amount = item.get("repetitions") or item.get("duration_seconds")
                complete = len(ex["sets"]) >= item["sets"] and all(
                    (s.get("repetitions") or s.get("duration_seconds")) >= amount for s in ex["sets"]
                )
                observations.setdefault(ex["exercise_id"], []).append({**ex, "complete": complete})
        reviews = sorted(program["reviews"], key=lambda r: r["week"])
        review = reviews[-1]["data"] if reviews else None
        for eid, samples in observations.items():
            if len(samples) < 2 or eid not in future_ids:
                continue
            samples = samples[-3:]
            difficulty = mean(s["difficulty"] for s in samples)
            direction = (
                -1 if difficulty >= 8 else 1 if difficulty <= 6 and all(s["complete"] for s in samples) else 0
            )
            if review and (review["workload"] == "hard" or not review["time_fit"]):
                direction = -1
            if not direction:
                continue
            loads = [s["load_kg"] for s in samples[-1]["sets"] if s.get("load_kg", 0) and s["load_kg"] > 0]
            changed = False
            before = after = ""
            for raw in weeks[effective - 1 :]:
                plan = WorkoutPlan.model_validate(raw["plan"])
                days = list(plan.days)
                for di, day in enumerate(days):
                    for ii, item in enumerate(day.items):
                        if item.exercise_id != eid:
                            continue
                        if loads:
                            baseline = mean(loads)
                            target = round(baseline * (0.9 if direction < 0 else 1.025), 2)
                            key = f"{day.weekday}:{eid}"
                            if raw["loads"].get(key) != target:
                                raw["loads"][key] = target
                                changed = True
                                before = f"{baseline:g} kg înregistrate"
                                after = f"{target:g} kg orientativ"
                        else:
                            amount = item.duration_seconds or item.repetitions
                            candidates = [
                                c
                                for c in options(BY_ID[eid], problem.profile)
                                if (
                                    c.sets == item.sets
                                    and ((c.duration_seconds or c.repetitions) - amount) * direction > 0
                                )
                                or (
                                    (c.duration_seconds or c.repetitions) == amount
                                    and (c.sets - item.sets) * direction > 0
                                )
                            ]
                            candidates.sort(
                                key=lambda c: (
                                    c.sets != item.sets,
                                    abs(c.sets - item.sets),
                                    abs((c.duration_seconds or c.repetitions) - amount),
                                )
                            )
                            for c in candidates:
                                items = list(day.items)
                                items[ii] = c
                                trial = list(days)
                                trial[di] = make_day(day.weekday, items, problem.profile)
                                candidate = WorkoutPlan(days=tuple(trial))
                                if not validate(candidate, problem):
                                    days = trial
                                    raw["plan"] = candidate.model_dump(mode="json")
                                    changed = True
                                    unit = "sec" if BY_ID[eid].timed else "repetări"
                                    before = f"{item.sets} × {amount} {unit}"
                                    after = f"{c.sets} × {c.duration_seconds or c.repetitions} {unit}"
                                    break
            if changed:
                changes.append(
                    {
                        "exercise": BY_ID[eid].name,
                        "before": before,
                        "after": after,
                        "reason": f"Dificultate medie {difficulty:.1f}/10 în ultimele {len(samples)} înregistrări. "
                        + (
                            "Reducem solicitarea."
                            if direction < 0
                            else "Propunem un progres mic, cu seriile finalizate."
                        ),
                    }
                )
    for raw in weeks[effective - 1 :]:
        errors = validate(WorkoutPlan.model_validate(raw["plan"]), problem)
        if errors:
            raise ValueError("Modificarea nu respectă profilul actual. Generează un program nou.")
    if not changes:
        raise ValueError("Nu avem încă suficiente dovezi pentru o ajustare utilă. Continuă jurnalul.")
    return {
        "base_version": program["version"],
        "effective_week": effective,
        "weeks": weeks,
        "changes": changes,
        "profile_hash": fingerprint(profile),
        "evidence_hash": evidence(program),
    }


def dispatch(request):
    action = request["action"]
    p = request.get("payload", {})
    if action == "catalog":
        return {
            "exercises": [e.model_dump(mode="json") for e in CATALOG],
            "archived_exercises": [e.model_dump(mode="json") for e in RETIRED.values()],
            "days": DAYS,
            "goals": GOALS,
            "equipment": EQUIPMENT,
            "limitations": LIMITATIONS,
            "muscles": MUSCLES,
            "environments": ENVIRONMENTS,
            "levels": LEVELS,
        }
    if action == "profile":
        return UserProfile.model_validate(p).model_dump(mode="json")
    if action == "generate":
        return generate_choices(p["profile"], p["seed"])
    if action == "describe":
        return [describe(WorkoutPlan.model_validate(w["plan"])) for w in p["weeks"]]
    if action == "start":
        profile = UserProfile.model_validate(p["profile"])
        plan = WorkoutPlan.model_validate(p["plan"])
        if validate(plan, OptimizationProblem(profile)):
            raise ValueError("Programul nu este compatibil cu profilul.")
        date.fromisoformat(p["today"])
        return {
            "id": p["id"],
            "starts_on": p["today"],
            "profile": profile.model_dump(mode="json"),
            "version": 1,
            "weeks": [{"plan": plan.model_dump(mode="json"), "loads": {}} for _ in range(8)],
            "logs": [],
            "reviews": [],
            "history": [],
            "proposal": None,
            "name": "Programul meu de 8 săptămâni",
        }
    if action == "log":
        program = p["program"]
        week = p["week"]
        weekday = p["weekday"]
        if not 1 <= week <= 8:
            raise ValueError("Săptămână inexistentă.")
        if any(r["week"] == week and r["weekday"] == weekday for r in program["logs"]):
            raise ValueError("Antrenamentul este deja salvat.")
        day = next((d for d in program["weeks"][week - 1]["plan"]["days"] if d["weekday"] == weekday), None)
        if not day:
            raise ValueError("Ziua nu există în program.")
        data = WorkoutInput.model_validate(p["data"])
        if {e.exercise_id for e in data.exercises} != {i["exercise_id"] for i in day["items"]} or len(
            data.exercises
        ) != len(day["items"]):
            raise ValueError("Înregistrează exact exercițiile din această zi.")
        if not scheduled(program, week, weekday) <= data.performed_on <= date.fromisoformat(p["today"]):
            raise ValueError("Data trebuie să fie între ziua programată și ziua de azi.")
        return {
            "id": p["id"],
            "version": program["version"],
            "week": week,
            "weekday": weekday,
            "snapshot": deepcopy(day),
            "data": data.model_dump(mode="json"),
        }
    if action == "review":
        if not any(log["week"] == p["week"] for log in p["program"]["logs"]):
            raise ValueError("Înregistrează întâi un antrenament din această săptămână.")
        return {"week": p["week"], "data": ReviewInput.model_validate(p["data"]).model_dump(mode="json")}
    if action == "propose":
        return proposal(p["program"], p["profile"], p["today"], p.get("replace_ids", []))
    if action == "accept":
        program = deepcopy(p["program"])
        prop = program["proposal"]
        if (
            not prop
            or prop["base_version"] != program["version"]
            or prop["evidence_hash"] != evidence(program)
            or prop["profile_hash"] != fingerprint(p["profile"])
        ):
            raise ValueError("Datele s-au schimbat. Solicită o recomandare actualizată.")
        if prop["effective_week"] <= week_number(program, p["today"]):
            raise ValueError("Săptămâna propusă a început. Solicită o recomandare nouă.")
        problem = OptimizationProblem(UserProfile.model_validate(p["profile"]))
        if any(
            validate(WorkoutPlan.model_validate(w["plan"]), problem)
            for w in prop["weeks"][prop["effective_week"] - 1 :]
        ):
            raise ValueError("Propunerea nu respectă profilul.")
        program["history"].append(
            {"version": program["version"], "weeks": program["weeks"], "reason": prop["changes"]}
        )
        program["weeks"] = prop["weeks"]
        program["version"] += 1
        program["proposal"] = None
        return program
    raise ValueError("Acțiune necunoscută.")


def validation_message(error):
    fields = {
        "age": "vârsta",
        "height_cm": "înălțimea",
        "weight_kg": "greutatea corpului",
        "frequency": "frecvența",
        "availability": "zilele disponibile",
        "level": "nivelul",
        "equipment": "echipamentul",
        "priorities": "prioritățile",
        "exercises": "exercițiile",
        "sets": "seriile",
        "load_kg": "greutatea externă",
        "difficulty": "dificultatea",
        "repetitions": "repetările",
        "duration_seconds": "secundele",
        "duration_minutes": "durata",
    }
    messages = []
    for item in error.errors()[:3]:
        context = item.get("ctx", {})
        if "error" in context:
            message = str(context["error"])
        elif "ge" in context:
            message = f"Valoarea minimă este {context['ge']}."
        elif "le" in context:
            message = f"Valoarea maximă este {context['le']}."
        elif item["type"] == "missing":
            message = "Completează acest câmp."
        else:
            message = "Verifică valoarea și limitele permise."
        path = " · ".join(fields.get(str(x), str(x)) for x in item["loc"] if not isinstance(x, int))
        messages.append((path + ": " if path else "") + message)
    return "\n".join(messages)


def handle(raw):
    try:
        return json.dumps(
            {"ok": True, "result": dispatch(json.loads(raw))}, ensure_ascii=False, allow_nan=False
        )
    except ValidationError as error:
        return json.dumps({"ok": False, "error": validation_message(error)}, ensure_ascii=False)
    except ValueError as error:
        return json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False)
    except Exception:
        return json.dumps(
            {
                "ok": False,
                "error": "Nu am putut procesa datele. Verifică profilul sau importă o copie de siguranță validă.",
            },
            ensure_ascii=False,
        )
