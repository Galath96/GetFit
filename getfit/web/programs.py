"""Authenticated program, workout journal, weekly review and proposal routes."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from getfit.catalog import BY_ID
from getfit.consumer import (
    ExerciseLog,
    LoggedSet,
    ReviewInput,
    WorkoutInput,
    current_week,
    scheduled_date,
    today,
)
from getfit.db import (
    ActiveProgram,
    AdaptationProposal,
    PlanRecord,
    ProgramVersion,
    ProgressRecord,
    TrainingProgram,
    WeeklyReview,
    WorkoutLog,
)
from getfit.domain import WorkoutPlan, fingerprint
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem
from getfit.presentation import describe
from getfit.program_engine import (
    build_proposal,
    day_for,
    evidence_fingerprint,
    program_context,
    refresh_recommendation,
    start_program,
    version_for,
)
from getfit.web.context import csrf_check, form_errors, identity, owned, profile_for, render


def register_programs(app: FastAPI):
    sessions = app.state.sessions

    @app.get("/program")
    def active_program(request: Request):
        user, _ = identity(request)
        with sessions() as db:
            pointer = db.get(ActiveProgram, user.id)
            target = f"/programs/{pointer.program_id}" if pointer else "/generate"
        return RedirectResponse(target, 303)

    @app.post("/plans/{plan_id}/start")
    async def activate_saved(request: Request, plan_id: str):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        profile = profile_for(request, user.id)
        with sessions.begin() as db:
            saved = owned(db, PlanRecord, plan_id, user.id)
            raw = saved.snapshot["result"]["best_plan"]
            if profile is None or validate(WorkoutPlan.model_validate(raw), OptimizationProblem(profile)):
                raise HTTPException(422, "Revizuiește profilul și generează un program compatibil.")
            program = start_program(db, user.id, saved, today())
            target = program.id
        return RedirectResponse(f"/programs/{target}", 303)

    @app.get("/programs/{program_id}")
    def program_page(request: Request, program_id: str, week: int | None = None, message: str = ""):
        user, _ = identity(request)
        with sessions() as db:
            program = owned(db, TrainingProgram, program_id, user.id)
            context = program_context(db, program)
            chosen = week if week is not None else context["week_number"]
            if not 1 <= chosen <= 8:
                raise HTTPException(404, "Săptămâna nu există.")
            available = {
                i["exercise_id"]: i["name"] for w in context["weeks"] for d in w["days"] for i in d["items"]
            }
        current = profile_for(request, user.id)
        incompatible = current is None or bool(
            validate(
                WorkoutPlan.model_validate(context["version"].weeks[chosen - 1]["plan"]),
                OptimizationProblem(current),
            )
        )
        return render(
            request,
            "program.html",
            incompatible=incompatible,
            **context,
            selected_week=chosen,
            exercise_names=available,
            message=message,
        )

    @app.get("/api/v1/programs/{program_id}")
    def program_json(request: Request, program_id: str):
        user, _ = identity(request)
        with sessions() as db:
            program = owned(db, TrainingProgram, program_id, user.id)
            version = version_for(db, program)
            return {
                "id": program.id,
                "starts_on": program.starts_on,
                "version": version.number,
                "weeks": version.weeks,
                "duration_weeks": 8,
            }

    @app.get("/programs/{program_id}/workouts/{week}/{weekday}")
    def workout_page(request: Request, program_id: str, week: int, weekday: int):
        user, _ = identity(request)
        with sessions() as db:
            program = owned(db, TrainingProgram, program_id, user.id)
            version = version_for(db, program)
            plan, _ = day_for(version, week, weekday)
            existing = db.scalar(
                select(WorkoutLog).where(
                    WorkoutLog.program_id == program_id,
                    WorkoutLog.week == week,
                    WorkoutLog.weekday == weekday,
                )
            )
            if existing:
                return RedirectResponse(f"/workouts/{existing.id}", 303)
            scheduled = scheduled_date(program.starts_on, week, weekday)
            if scheduled > today():
                raise HTTPException(422, "Poți înregistra acest antrenament începând cu data programată.")
            day = next(d for d in describe(plan) if d["weekday"] == weekday)
            for item in day["items"]:
                item["uses_load"] = bool(BY_ID[item["exercise_id"]].equipment)
                item["load_kg"] = version.weeks[week - 1]["loads"].get(f"{weekday}:{item['exercise_id']}")
        return render(
            request,
            "workout_log.html",
            program=program,
            version=version,
            day=day,
            week=week,
            scheduled=scheduled,
            today=today(),
        )

    @app.post("/programs/{program_id}/workouts/{week}/{weekday}")
    async def record_workout(request: Request, program_id: str, week: int, weekday: int):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        profile = profile_for(request, user.id)
        try:
            with sessions.begin() as db:
                program = owned(db, TrainingProgram, program_id, user.id)
                version = version_for(db, program)
                if int(str(form.get("version", "0"))) != program.current_version:
                    raise HTTPException(
                        409, "Programul a fost actualizat. Reîncarcă formularul antrenamentului."
                    )
                _, day = day_for(version, week, weekday)
                rows = []
                for index, item in enumerate(day.items):
                    skipped = form.get(f"skip_{index}") == "on"
                    sets = []
                    if not skipped:
                        for set_index in range(10):
                            key = f"set_{index}_{set_index}"
                            if form.get(key + "_done") != "on":
                                continue
                            amount = int(str(form.get(key + "_amount", "")))
                            load = form.get(key + "_load")
                            sets.append(
                                LoggedSet(
                                    repetitions=amount if item.repetitions is not None else None,
                                    duration_seconds=amount if item.duration_seconds is not None else None,
                                    load_kg=float(str(load)) if load else None,
                                )
                            )
                    rows.append(
                        ExerciseLog(
                            exercise_id=item.exercise_id,
                            skipped=skipped,
                            sets=tuple(sets),
                            difficulty=int(str(form[f"difficulty_{index}"])) if not skipped else None,
                            notes=str(form.get(f"notes_{index}", "")),
                        )
                    )
                entry = WorkoutInput(
                    performed_on=str(form.get("performed_on", "")),
                    duration_minutes=int(str(form.get("duration_minutes", ""))),
                    weight_kg=float(str(form["weight_kg"])) if form.get("weight_kg") else None,
                    notes=str(form.get("notes", "")),
                    exercises=tuple(rows),
                )
                if not scheduled_date(program.starts_on, week, weekday) <= entry.performed_on <= today():
                    raise ValueError("Data trebuie să fie între ziua programată și ziua de azi.")
                if db.scalar(
                    select(WorkoutLog).where(
                        WorkoutLog.program_id == program_id,
                        WorkoutLog.week == week,
                        WorkoutLog.weekday == weekday,
                    )
                ):
                    raise HTTPException(409, "Acest antrenament este deja înregistrat.")
                data = entry.model_dump(mode="json")
                difficulties = [e.difficulty for e in entry.exercises if not e.skipped]
                progress = ProgressRecord(
                    user_id=user.id,
                    performed_on=entry.performed_on.isoformat(),
                    data={
                        **data,
                        "effort": round(sum(difficulties) / len(difficulties)) if difficulties else 1,
                    },
                )
                db.add(progress)
                db.flush()
                log = WorkoutLog(
                    user_id=user.id,
                    program_id=program.id,
                    version_id=version.id,
                    progress_id=progress.id,
                    week=week,
                    weekday=weekday,
                    snapshot={"day": day.model_dump(mode="json"), "loads": version.weeks[week - 1]["loads"]},
                    data=data,
                )
                db.add(log)
                db.flush()
                target = log.id
                refresh_recommendation(db, program, profile)
        except (ValidationError, ValueError, KeyError) as error:
            raise HTTPException(
                422,
                form_errors(error)
                if isinstance(error, ValidationError)
                else "Verifică datele: " + str(error),
            ) from error
        except IntegrityError as error:
            raise HTTPException(409, "Acest antrenament a fost deja salvat.") from error
        return RedirectResponse(f"/workouts/{target}", 303)

    @app.get("/workouts/{log_id}")
    def logged_workout(request: Request, log_id: str):
        user, _ = identity(request)
        with sessions() as db:
            log = owned(db, WorkoutLog, log_id, user.id)
            pending = db.scalar(
                select(AdaptationProposal).where(
                    AdaptationProposal.program_id == log.program_id, AdaptationProposal.status == "pending"
                )
            )
        return render(request, "workout_detail.html", log=log, catalog=BY_ID, pending=bool(pending))

    @app.post("/programs/{program_id}/review/{week}")
    async def weekly_review(request: Request, program_id: str, week: int):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        profile = profile_for(request, user.id)
        try:
            review = ReviewInput(
                satisfaction=int(str(form.get("satisfaction", ""))),
                workload=str(form.get("workload", "")),
                time_fit=form.get("time_fit") == "on",
                notes=str(form.get("notes", "")),
                replace_ids=tuple(form.getlist("replace_ids")),
            )
        except (ValidationError, ValueError) as error:
            raise HTTPException(
                422, form_errors(error) if isinstance(error, ValidationError) else str(error)
            ) from error
        with sessions.begin() as db:
            program = owned(db, TrainingProgram, program_id, user.id)
            if not 1 <= week <= min(8, current_week(program.starts_on)):
                raise HTTPException(422, "Poți evalua doar o săptămână începută.")
            if not db.scalar(
                select(WorkoutLog).where(WorkoutLog.program_id == program.id, WorkoutLog.week == week)
            ):
                raise HTTPException(422, "Înregistrează întâi un antrenament din această săptămână.")
            allowed = {
                i.exercise_id
                for d in WorkoutPlan.model_validate(version_for(db, program).weeks[week - 1]["plan"]).days
                for i in d.items
            }
            if set(review.replace_ids) - allowed:
                raise HTTPException(422, "Alege exerciții din săptămâna evaluată.")
            existing = db.scalar(
                select(WeeklyReview).where(WeeklyReview.program_id == program.id, WeeklyReview.week == week)
            )
            if existing:
                existing.data = review.model_dump(mode="json")
            else:
                db.add(
                    WeeklyReview(
                        user_id=user.id, program_id=program.id, week=week, data=review.model_dump(mode="json")
                    )
                )
            db.flush()
            refresh_recommendation(db, program, profile)
        return RedirectResponse(f"/programs/{program_id}?week={week}&message=review", 303)

    @app.post("/programs/{program_id}/recommend")
    async def recommend(request: Request, program_id: str):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        profile = profile_for(request, user.id)
        with sessions.begin() as db:
            program = owned(db, TrainingProgram, program_id, user.id)
            if profile is None:
                raise HTTPException(422, "Completează profilul.")
            review_row = db.scalar(
                select(WeeklyReview)
                .where(WeeklyReview.program_id == program.id)
                .order_by(WeeklyReview.week.desc())
                .limit(1)
            )
            review = ReviewInput.model_validate(review_row.data) if review_row else None
            ids = tuple(form.getlist("replace_ids")) or (review.replace_ids if review else ())
            build_proposal(db, program, profile, replace_ids=ids, review=review)
        return RedirectResponse(f"/programs/{program_id}?message=proposal", 303)

    @app.post("/proposals/{proposal_id}/{decision}")
    async def decide(request: Request, proposal_id: str, decision: str):
        user, _ = identity(request)
        csrf_check(request, await request.form())
        if decision not in ("accept", "reject"):
            raise HTTPException(404, "Acțiune necunoscută.")
        profile = profile_for(request, user.id)
        with sessions.begin() as db:
            proposal = owned(db, AdaptationProposal, proposal_id, user.id)
            program = owned(db, TrainingProgram, proposal.program_id, user.id)
            if proposal.status != "pending" or program.current_version != proposal.base_version:
                raise HTTPException(409, "Propunerea a expirat sau a fost deja procesată.")
            if decision == "reject":
                proposal.status = "rejected"
            else:
                if proposal.effective_week <= current_week(program.starts_on):
                    raise HTTPException(
                        409, "Săptămâna propusă a început. Solicită o recomandare actualizată."
                    )
                if (
                    profile is None
                    or fingerprint(profile) != proposal.profile_fingerprint
                    or any(
                        validate(WorkoutPlan.model_validate(w["plan"]), OptimizationProblem(profile))
                        for w in proposal.weeks[proposal.effective_week - 1 :]
                    )
                ):
                    raise HTTPException(409, "Profilul s-a schimbat. Solicită o recomandare actualizată.")
                if proposal.evidence_fingerprint and proposal.evidence_fingerprint != evidence_fingerprint(
                    db, program.id
                ):
                    raise HTTPException(
                        409, "Jurnalul sau feedbackul s-au schimbat. Solicită o recomandare actualizată."
                    )
                if db.scalar(
                    select(WorkoutLog).where(
                        WorkoutLog.program_id == program.id, WorkoutLog.week >= proposal.effective_week
                    )
                ):
                    raise HTTPException(409, "Există deja antrenamente efectuate în perioada propusă.")
                changed = db.execute(
                    update(TrainingProgram)
                    .where(
                        TrainingProgram.id == program.id,
                        TrainingProgram.current_version == proposal.base_version,
                    )
                    .values(current_version=proposal.base_version + 1)
                )
                if changed.rowcount != 1:
                    raise HTTPException(409, "Programul s-a schimbat. Reîncarcă pagina.")
                db.add(
                    ProgramVersion(
                        program_id=program.id,
                        number=proposal.base_version + 1,
                        weeks=proposal.weeks,
                        reason="Ajustare acceptată de utilizator.",
                    )
                )
                proposal.status = "accepted"
        return RedirectResponse(f"/programs/{program.id}?message={decision}", 303)
