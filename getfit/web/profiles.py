"""Rute GetFit: profiles."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select

from getfit.catalog import BY_ID, CATALOG, eligible
from getfit.db import ActiveProgram, PlanRecord, ProfileRecord, RunRecord, TrainingProgram
from getfit.domain import (
    Availability,
    UserProfile,
)
from getfit.program_engine import program_context
from getfit.web.context import csrf_check, form_errors, identity, profile_for, render


def register_profiles(app: FastAPI) -> None:
    sessions = app.state.sessions

    @app.get("/dashboard")
    def dashboard(request: Request):
        user, _ = identity(request)
        with sessions() as db:
            plans = db.scalars(
                select(PlanRecord).where(PlanRecord.user_id == user.id).order_by(PlanRecord.created_at.desc())
            ).all()
            runs = db.scalars(
                select(RunRecord)
                .where(RunRecord.user_id == user.id)
                .order_by(RunRecord.created_at.desc())
                .limit(5)
            ).all()
            pointer = db.get(ActiveProgram, user.id)
            active = program_context(db, db.get(TrainingProgram, pointer.program_id)) if pointer else None
        return render(
            request,
            "dashboard.html",
            profile=profile_for(request, user.id),
            plans=plans,
            runs=runs,
            active_program=active,
        )

    @app.get("/profile")
    def profile_page(request: Request):
        user, _ = identity(request)
        profile = profile_for(request, user.id)
        with sessions() as db:
            record = db.get(ProfileRecord, user.id)
            revision = record.revision if record else 0
        return render(
            request,
            "profile.html",
            profile=profile or UserProfile(),
            revision=revision,
            catalog=CATALOG,
            saved=False,
            error=None,
        )

    @app.post("/profile")
    async def save_profile(request: Request):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        try:
            availability = tuple(
                Availability(weekday=int(d), minutes=int(str(form.get(f"minutes_{d}", "45"))))
                for d in form.getlist("days")
            )
            profile = UserProfile(
                age=int(str(form.get("age", ""))),
                sex=str(form.get("sex", "unspecified")),
                weight_kg=float(str(form["weight_kg"])) if form.get("weight_kg") else None,
                height_cm=float(str(form.get("height_cm", ""))),
                goal=str(form.get("goal")),
                level=int(str(form.get("level", ""))),
                frequency=int(str(form.get("frequency", ""))),
                availability=availability,
                environment=str(form.get("environment")),
                equipment=frozenset(form.getlist("equipment")),
                priorities=frozenset(form.getlist("priorities")),
                preferred=frozenset(form.getlist("preferred")),
                excluded=frozenset(form.getlist("excluded")),
                limitations=frozenset(form.getlist("limitations")),
                risk_flag=form.get("risk_flag") == "on",
                limitation_notes=str(form.get("limitation_notes", "")),
            )
            if (profile.preferred | profile.excluded) - BY_ID.keys():
                raise ValueError("Exercițiu necunoscut în preferințe.")
            revision = int(str(form.get("revision", "0")))
        except (ValidationError, ValueError) as error:
            message = form_errors(error) if isinstance(error, ValidationError) else str(error)
            return render(request, "error.html", status_code=422, code=422, message=message)
        with sessions.begin() as db:
            record = db.get(ProfileRecord, user.id)
            if record:
                if revision != record.revision:
                    raise HTTPException(409, "Profilul s-a schimbat. Reîncarcă formularul.")
                record.data, record.revision = profile.model_dump(mode="json"), record.revision + 1
            else:
                if revision != 0:
                    raise HTTPException(409, "Reîncarcă formularul profilului.")
                db.add(ProfileRecord(user_id=user.id, data=profile.model_dump(mode="json")))
        return RedirectResponse("/generate", 303)

    @app.get("/exercises")
    def exercises(request: Request, q: str = "", muscle: str = "", compatible: bool = False):
        user, _ = identity(request, required=False)
        profile = profile_for(request, user.id) if user else None
        rows = [
            e
            for e in CATALOG
            if (not q or q.casefold() in e.name.casefold())
            and (not muscle or e.muscle == muscle)
            and (not compatible or (profile and eligible(e, profile)))
        ]
        return render(
            request, "catalog.html", catalog=rows, q=q, muscle=muscle, compatible=compatible, profile=profile
        )
