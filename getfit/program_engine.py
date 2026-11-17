"""Eight-week schedules and conservative, explicitly accepted recommendations."""

from copy import deepcopy
from statistics import mean

from fastapi import HTTPException
from sqlalchemy import select

from getfit.catalog import BY_ID
from getfit.consumer import current_week, scheduled_date, today
from getfit.db import (
    ActiveProgram,
    AdaptationProposal,
    ProgramVersion,
    TrainingProgram,
    WeeklyReview,
    WorkoutLog,
)
from getfit.domain import WorkoutPlan, fingerprint
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem, item_seconds, make_day, options
from getfit.presentation import describe


def version_for(db, program):
    return db.scalar(
        select(ProgramVersion).where(
            ProgramVersion.program_id == program.id, ProgramVersion.number == program.current_version
        )
    )


def evidence_fingerprint(db, program_id):
    logs = db.scalars(
        select(WorkoutLog).where(WorkoutLog.program_id == program_id).order_by(WorkoutLog.id)
    ).all()
    reviews = db.scalars(
        select(WeeklyReview).where(WeeklyReview.program_id == program_id).order_by(WeeklyReview.id)
    ).all()
    return fingerprint(
        {
            "logs": [{"id": r.id, "data": r.data, "snapshot": r.snapshot} for r in logs],
            "reviews": [{"id": r.id, "data": r.data} for r in reviews],
        }
    )


def refresh_recommendation(db, program, profile):
    """A failed optional recommendation must never discard a saved workout or review."""
    if profile is None:
        return
    pending = db.scalars(
        select(AdaptationProposal).where(
            AdaptationProposal.program_id == program.id, AdaptationProposal.status == "pending"
        )
    ).all()
    # An explicit replacement request takes precedence over automatic load recommendations.
    if any(p.evidence_fingerprint is None for p in pending):
        return
    for proposal in pending:
        proposal.status = "stale"
    db.flush()
    try:
        with db.begin_nested():
            row = db.scalar(
                select(WeeklyReview)
                .where(WeeklyReview.program_id == program.id)
                .order_by(WeeklyReview.week.desc())
                .limit(1)
            )
            from getfit.consumer import ReviewInput

            review = ReviewInput.model_validate(row.data) if row else None
            build_proposal(db, program, profile, review=review)
    except HTTPException as error:
        if error.status_code != 422:
            raise


def start_program(db, user_id, saved, starts_on):
    program = TrainingProgram(
        user_id=user_id,
        plan_id=saved.id,
        name="Programul meu de 8 săptămâni",
        starts_on=starts_on.isoformat(),
        profile=deepcopy(saved.snapshot["profile"]),
    )
    db.add(program)
    db.flush()
    plan = saved.snapshot["result"]["best_plan"]
    db.add(
        ProgramVersion(
            program_id=program.id,
            number=1,
            weeks=[{"plan": deepcopy(plan), "loads": {}} for _ in range(8)],
            reason="Program ales de utilizator.",
        )
    )
    pointer = db.get(ActiveProgram, user_id)
    if pointer:
        pointer.program_id = program.id
    else:
        db.add(ActiveProgram(user_id=user_id, program_id=program.id))
    db.flush()
    return program


def program_context(db, program):
    version = version_for(db, program)
    logs = db.scalars(select(WorkoutLog).where(WorkoutLog.program_id == program.id)).all()
    logged = {(r.week, r.weekday): r for r in logs}
    weeks = []
    for number, raw in enumerate(version.weeks, 1):
        days = describe(WorkoutPlan.model_validate(raw["plan"]))
        for day in days:
            day["date"] = scheduled_date(program.starts_on, number, day["weekday"])
            day["log"] = logged.get((number, day["weekday"]))
            day["can_log"] = day["date"] <= today() and not day["log"]
            for item in day["items"]:
                item["load_kg"] = raw["loads"].get(f"{day['weekday']}:{item['exercise_id']}")
        weeks.append({"number": number, "days": sorted(days, key=lambda d: d["date"])})
    reviews = db.scalars(select(WeeklyReview).where(WeeklyReview.program_id == program.id)).all()
    proposals = db.scalars(
        select(AdaptationProposal).where(
            AdaptationProposal.program_id == program.id,
            AdaptationProposal.status == "pending",
            AdaptationProposal.base_version == program.current_version,
        )
    ).all()
    pointer = db.get(ActiveProgram, program.user_id)
    return {
        "program": program,
        "version": version,
        "weeks": weeks,
        "week_number": max(1, min(8, current_week(program.starts_on))),
        "completed": len(logs),
        "total": sum(len(w["days"]) for w in weeks),
        "proposals": proposals,
        "reviews": {r.week: r for r in reviews},
        "active": pointer is not None and pointer.program_id == program.id,
        "today": today(),
        "finished": current_week(program.starts_on) > 8,
    }


def day_for(version, week, weekday):
    if not 1 <= week <= 8:
        raise HTTPException(404, "Săptămâna nu există.")
    plan = WorkoutPlan.model_validate(version.weeks[week - 1]["plan"])
    day = next((d for d in plan.days if d.weekday == weekday), None)
    if day is None:
        raise HTTPException(404, "Nu ai un antrenament în această zi.")
    return plan, day


def check_future(program, logs):
    week = max(current_week(program.starts_on) + 1, max((r.week for r in logs), default=0) + 1)
    if week > 8:
        raise HTTPException(
            422, "Nu mai sunt săptămâni viitoare în acest program. Poți genera un program nou."
        )
    return week


def replace_in_plan(plan, ids, problem):
    days = list(plan.days)
    changed = {}
    for day_index, day in enumerate(days):
        items = list(day.items)
        for index, item in enumerate(items):
            if item.exercise_id not in ids:
                continue
            old = BY_ID[item.exercise_id]
            candidates = [
                option
                for ex in problem.exercises
                if ex.muscle == old.muscle and ex.id != old.id and ex.id not in ids
                for option in options(ex, problem.profile)
            ]
            candidates.sort(key=lambda x: (abs(item_seconds(x) - item_seconds(item)), x.exercise_id))
            for candidate in candidates:
                trial = items[:index] + [candidate] + items[index + 1 :]
                trial_days = days[:]
                trial_days[day_index] = make_day(day.weekday, trial, problem.profile)
                trial_plan = WorkoutPlan(days=tuple(trial_days))
                if not validate(trial_plan, problem):
                    items = trial
                    days = trial_days
                    changed.setdefault(item.exercise_id, set()).add(BY_ID[candidate.exercise_id].name)
                    break
            else:
                raise ValueError(
                    f"Nu există o înlocuire compatibilă pentru {old.name}. Revizuiește echipamentul sau excluderile."
                )
    return WorkoutPlan(days=tuple(days)), changed


def build_proposal(db, program, profile, replace_ids=(), review=None):
    version = version_for(db, program)
    logs = db.scalars(
        select(WorkoutLog).where(WorkoutLog.program_id == program.id).order_by(WorkoutLog.created_at)
    ).all()
    effective = check_future(program, logs)
    problem = OptimizationProblem(profile)
    if problem.preflight():
        raise HTTPException(422, " ".join(problem.preflight()))
    weeks = deepcopy(version.weeks)
    changes = []
    present = {
        i.exercise_id
        for w in weeks[effective - 1 :]
        for d in WorkoutPlan.model_validate(w["plan"]).days
        for i in d.items
    }
    if set(replace_ids) - present:
        raise HTTPException(422, "Alege exerciții din săptămânile viitoare.")
    if replace_ids:
        alternatives = {}
        for raw in weeks[effective - 1 :]:
            try:
                updated, replacements = replace_in_plan(
                    WorkoutPlan.model_validate(raw["plan"]), set(replace_ids), problem
                )
            except ValueError as error:
                raise HTTPException(422, str(error)) from error
            for original, names in replacements.items():
                alternatives.setdefault(original, set()).update(names)
            raw["plan"] = updated.model_dump(mode="json")
            raw["loads"] = {k: v for k, v in raw["loads"].items() if k.split(":", 1)[1] not in replace_ids}
        changes.extend(
            {
                "exercise": BY_ID[e].name,
                "reason": "Ai cerut o alternativă pentru acest exercițiu.",
                "before": BY_ID[e].name,
                "after": ", ".join(sorted(alternatives.get(e, ()))),
            }
            for e in replace_ids
        )
    else:
        current_logs = [r for r in logs if r.version_id == version.id]
        if len(current_logs) < 3:
            raise HTTPException(
                422,
                "Înregistrează cel puțin 3 antrenamente pe această versiune pentru recomandări de încărcare. Poți cere separat înlocuirea unui exercițiu.",
            )
        observations = {}
        for record in current_logs[-12:]:
            for exercise in record.data["exercises"]:
                if not exercise["skipped"]:
                    prescribed = next(
                        i
                        for i in record.snapshot["day"]["items"]
                        if i["exercise_id"] == exercise["exercise_id"]
                    )
                    amount = prescribed.get("repetitions") or prescribed.get("duration_seconds")
                    complete = len(exercise["sets"]) >= prescribed["sets"] and all(
                        (s.get("repetitions") or s.get("duration_seconds")) >= amount
                        for s in exercise["sets"]
                    )
                    observations.setdefault(exercise["exercise_id"], []).append(
                        {**exercise, "complete": complete}
                    )
        for exercise_id, samples in observations.items():
            if len(samples) < 2 or exercise_id not in present:
                continue
            samples = samples[-3:]
            difficulty = mean(s["difficulty"] for s in samples)
            direction = (
                -1
                if difficulty >= 8
                else (1 if difficulty <= 6 and all(s["complete"] for s in samples) else 0)
            )
            if review and (review.workload == "hard" or not review.time_fit):
                direction = -1
            if not direction:
                continue
            loads = [
                s["load_kg"] for e in samples[-1:] for s in e["sets"] if s["load_kg"] and s["load_kg"] > 0
            ]
            ex = BY_ID[exercise_id]
            reason = f"Dificultatea medie în ultimele {len(samples)} înregistrări: {difficulty:.1f}/10. " + (
                "Propunem un pas mai ușor." if direction < 0 else "Propunem un pas mic de progres."
            )
            if review and (review.workload == "hard" or not review.time_fit):
                reason += " Ai semnalat și dificultăți cu volumul sau timpul în feedbackul săptămânal."
            changed = False
            before_text = after_text = ""
            for raw in weeks[effective - 1 :]:
                plan = WorkoutPlan.model_validate(raw["plan"])
                days = list(plan.days)
                for di, day in enumerate(days):
                    for ii, item in enumerate(day.items):
                        if item.exercise_id != exercise_id:
                            continue
                        if loads:
                            baseline = mean(loads)
                            target = round(baseline * (0.90 if direction < 0 else 1.025), 2)
                            key = f"{day.weekday}:{exercise_id}"
                            if target != raw["loads"].get(key):
                                raw["loads"][key] = target
                                changed = True
                                before_text, after_text = (
                                    f"{baseline:g} kg înregistrate",
                                    f"{target:g} kg orientativ",
                                )
                        else:
                            value = item.duration_seconds or item.repetitions
                            candidates = [
                                c
                                for c in options(ex, profile)
                                if (
                                    c.sets == item.sets
                                    and ((c.duration_seconds or c.repetitions) - value) * direction > 0
                                )
                                or (
                                    (c.duration_seconds or c.repetitions) == value
                                    and (c.sets - item.sets) * direction > 0
                                )
                            ]
                            candidates.sort(
                                key=lambda c: (
                                    c.sets != item.sets,
                                    abs(c.sets - item.sets),
                                    abs((c.duration_seconds or c.repetitions) - value),
                                )
                            )
                            for candidate in candidates:
                                items = list(day.items)
                                items[ii] = candidate
                                trial = list(days)
                                trial[di] = make_day(day.weekday, items, profile)
                                if not validate(WorkoutPlan(days=tuple(trial)), problem):
                                    days = trial
                                    raw["plan"] = WorkoutPlan(days=tuple(days)).model_dump(mode="json")
                                    changed = True
                                    unit = "s" if ex.timed else "repetări"
                                    before_text, after_text = (
                                        f"{item.sets} serii × {value} {unit}",
                                        f"{candidate.sets} serii × {candidate.duration_seconds or candidate.repetitions} {unit}",
                                    )
                                    break
                if validate(WorkoutPlan.model_validate(raw["plan"]), problem):
                    raise HTTPException(
                        422, "Profilul s-a schimbat. Generează un program compatibil cu datele actuale."
                    )
            if changed:
                changes.append(
                    {"exercise": ex.name, "reason": reason, "before": before_text, "after": after_text}
                )
    for raw in weeks[effective - 1 :]:
        if validate(WorkoutPlan.model_validate(raw["plan"]), problem):
            raise HTTPException(422, "Modificarea nu respectă profilul actual. Generează un program nou.")
    if not changes:
        raise HTTPException(
            422,
            "Nu avem încă dovezi suficiente pentru o ajustare utilă. Continuă să înregistrezi antrenamentele; poți cere o înlocuire manuală.",
        )
    profile_hash = fingerprint(profile)
    evidence_hash = None if replace_ids else evidence_fingerprint(db, program.id)
    for pending in db.scalars(
        select(AdaptationProposal).where(
            AdaptationProposal.program_id == program.id, AdaptationProposal.status == "pending"
        )
    ):
        if (
            pending.base_version == program.current_version
            and pending.weeks == weeks
            and pending.effective_week == effective
            and pending.profile_fingerprint == profile_hash
            and pending.evidence_fingerprint == evidence_hash
        ):
            return pending
        pending.status = "superseded"
    proposal = AdaptationProposal(
        user_id=program.user_id,
        program_id=program.id,
        base_version=program.current_version,
        profile_fingerprint=profile_hash,
        evidence_fingerprint=evidence_hash,
        effective_week=effective,
        weeks=weeks,
        changes=changes,
    )
    db.add(proposal)
    db.flush()
    return proposal
