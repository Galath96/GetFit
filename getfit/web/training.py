"""Rute GetFit: training."""

import asyncio
import csv
import io
import secrets
from datetime import date

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy import select

from getfit.consumer import choices_for_run, generate_choices, today
from getfit.db import PlanRecord, RunRecord, TrainingProgram
from getfit.domain import WorkoutPlan
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem
from getfit.program_engine import start_program
from getfit.web.context import (
    csrf_check,
    identity,
    owned,
    profile_for,
    render,
)


def register_training(app: FastAPI) -> None:
    sessions = app.state.sessions

    @app.get("/generate")
    def generator_page(request: Request):
        user, _ = identity(request)
        profile = profile_for(request, user.id)
        if profile is None:
            return RedirectResponse("/profile", 303)
        return render(
            request, "generate.html", profile=profile, diagnostics=OptimizationProblem(profile).preflight()
        )

    @app.post("/generate")
    async def generate_plan(request: Request):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        profile = profile_for(request, user.id)
        if profile is None:
            raise HTTPException(422, "Completează întâi profilul.")
        diagnostics = OptimizationProblem(profile).preflight()
        if diagnostics:
            raise HTTPException(422, " ".join(diagnostics))
        seed = secrets.randbelow(2147483647)
        if user.id in app.state.active_users or len(app.state.active_users) >= 4:
            raise HTTPException(
                409, "Există deja o generare în curs sau coada este plină. Așteaptă și reîncearcă."
            )
        app.state.active_users.add(user.id)
        try:
            if app.state.pool:
                results = await asyncio.get_running_loop().run_in_executor(
                    app.state.pool,
                    generate_choices,
                    profile.model_dump(mode="json"),
                    seed,
                )
            else:
                results = generate_choices(profile.model_dump(mode="json"), seed)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        finally:
            app.state.active_users.discard(user.id)
        with sessions.begin() as db:
            run = RunRecord(user_id=user.id, profile=profile.model_dump(mode="json"), results=results)
            db.add(run)
            db.flush()
            run_id = run.id
        return RedirectResponse(f"/runs/{run_id}", 303)

    @app.get("/runs/{run_id}")
    def run_page(request: Request, run_id: str):
        user, _ = identity(request)
        with sessions() as db:
            run = owned(db, RunRecord, run_id, user.id)
        return render(request, "results.html", run=run, results=choices_for_run(run), today=today())

    @app.get("/api/v1/runs/{run_id}")
    def run_json(request: Request, run_id: str):
        user, _ = identity(request)
        with sessions() as db:
            run = owned(db, RunRecord, run_id, user.id)
            return {
                "id": run.id,
                "results": [{k: v for k, v in r.items() if k != "source"} for r in choices_for_run(run)],
            }

    @app.post("/runs/{run_id}/save")
    async def save_plan(request: Request, run_id: str):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        with sessions.begin() as db:
            run = owned(db, RunRecord, run_id, user.id)
            choices = choices_for_run(run)
            variant = str(form.get("variant", ""))
            if not variant and form.get("algorithm"):
                variant = next((r["variant_id"] for r in choices if r["source"] == form.get("algorithm")), "")
            result = next((r for r in choices if r["variant_id"] == variant), None)
            if result is None:
                raise HTTPException(422, "Alege una dintre programele propuse.")
            profile = profile_for(request, user.id)
            if profile is None or profile.model_dump(mode="json") != run.profile:
                raise HTTPException(409, "Profilul s-a schimbat. Generează programe pentru datele actuale.")
            if validate(WorkoutPlan.model_validate(result["plan"]), OptimizationProblem(profile)):
                raise HTTPException(422, "Programul nu este compatibil cu profilul.")
            try:
                starts_on = date.fromisoformat(str(form.get("starts_on") or today().isoformat()))
                if not today() <= starts_on <= today().fromordinal(today().toordinal() + 30):
                    raise ValueError()
            except ValueError as error:
                raise HTTPException(422, "Alege o dată de început în următoarele 30 de zile.") from error
            existing = db.scalar(
                select(PlanRecord).where(
                    PlanRecord.user_id == user.id,
                    PlanRecord.run_id == run_id,
                    PlanRecord.algorithm == result["source"],
                )
            )
            if existing:
                program = db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == existing.id))
                if program:
                    return RedirectResponse(f"/programs/{program.id}", 303)
                saved = existing
            else:
                saved = PlanRecord(
                    user_id=user.id,
                    run_id=run.id,
                    algorithm=result["source"],
                    name=f"Program de antrenament · varianta {int(variant) + 1}",
                    snapshot={
                        "profile": run.profile,
                        "result": {"best_plan": result["plan"], "days": result["days"]},
                    },
                )
                db.add(saved)
                db.flush()
            program = start_program(db, user.id, saved, starts_on)
            program_id = program.id
        return RedirectResponse(f"/programs/{program_id}", 303)

    @app.get("/plans")
    def plans_page(request: Request):
        user, _ = identity(request)
        with sessions() as db:
            plans = db.scalars(
                select(PlanRecord).where(PlanRecord.user_id == user.id).order_by(PlanRecord.created_at.desc())
            ).all()
        with sessions() as db:
            programs = db.scalars(
                select(TrainingProgram)
                .where(TrainingProgram.user_id == user.id)
                .order_by(TrainingProgram.created_at.desc())
            ).all()
        return render(request, "plans.html", plans=plans, programs=programs)

    @app.get("/plans/{plan_id}")
    def plan_page(request: Request, plan_id: str):
        user, _ = identity(request)
        with sessions() as db:
            plan = owned(db, PlanRecord, plan_id, user.id)
        current = profile_for(request, user.id)
        return render(
            request,
            "plan.html",
            plan=plan,
            result=plan.snapshot["result"],
            stale=current is None or current.model_dump(mode="json") != plan.snapshot["profile"],
        )

    @app.get("/plans/{plan_id}/export")
    def export_plan(request: Request, plan_id: str, format: str = "json"):
        user, _ = identity(request)
        with sessions() as db:
            plan = owned(db, PlanRecord, plan_id, user.id)
        headers = {
            "Content-Disposition": f'attachment; filename="getfit-{plan_id}.{format if format in ("json", "csv") else "txt"}"',
            "Cache-Control": "no-store",
        }
        if format == "json":
            return JSONResponse(plan.snapshot, headers=headers)
        if format != "csv":
            raise HTTPException(422, "Format permis: json sau csv.")
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Zi", "Exercițiu", "Serii", "Repetări", "Secunde", "Pauză", "Per parte"])
        for day in plan.snapshot["result"]["days"]:
            for warmup in day["warmup"]:
                writer.writerow(
                    [day["name"], "Încălzire: " + warmup["name"], 1, "", warmup["seconds"], 0, False]
                )
            for item in day["items"]:
                writer.writerow(
                    [
                        day["name"],
                        item["name"],
                        item["sets"],
                        item["repetitions"],
                        item["duration_seconds"],
                        item["rest_seconds"],
                        item["per_side"],
                    ]
                )
        return Response("\ufeff" + buffer.getvalue(), media_type="text/csv; charset=utf-8", headers=headers)

    @app.post("/plans/{plan_id}/delete")
    async def delete_plan(request: Request, plan_id: str):
        user, _ = identity(request)
        csrf_check(request, await request.form())
        with sessions.begin() as db:
            db.delete(owned(db, PlanRecord, plan_id, user.id))
        return RedirectResponse("/plans", 303)
