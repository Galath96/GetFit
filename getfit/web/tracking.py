"""Rute GetFit: tracking."""

from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select

from getfit.db import ActiveProgram, ProgressRecord, WorkoutLog
from getfit.domain import (
    ProgressInput,
)
from getfit.presentation import weight_svg
from getfit.web.context import csrf_check, form_errors, identity, owned, render


def register_tracking(app: FastAPI) -> None:
    sessions = app.state.sessions

    @app.get("/progress")
    def progress_page(request: Request):
        user, _ = identity(request)
        with sessions() as db:
            entries = db.scalars(
                select(ProgressRecord)
                .where(ProgressRecord.user_id == user.id)
                .order_by(ProgressRecord.performed_on.desc())
            ).all()
            detailed = {
                r.progress_id: r.id
                for r in db.scalars(select(WorkoutLog).where(WorkoutLog.user_id == user.id))
            }
            active = db.get(ActiveProgram, user.id)
        return render(
            request,
            "progress.html",
            detailed=detailed,
            active_program_id=active.program_id if active else None,
            entries=entries,
            chart=weight_svg([e.data for e in entries]),
            today=datetime.now(ZoneInfo("Europe/Chisinau")).date(),
        )

    @app.post("/progress")
    async def add_progress(request: Request):
        user, _ = identity(request)
        form = await request.form()
        csrf_check(request, form)
        try:
            entry = ProgressInput(
                performed_on=str(form.get("performed_on", "")),
                duration_minutes=int(str(form.get("duration_minutes", ""))),
                weight_kg=float(str(form["weight_kg"])) if form.get("weight_kg") else None,
                effort=int(str(form.get("effort", "5"))),
                notes=str(form.get("notes", "")),
            )
            if entry.performed_on > datetime.now(ZoneInfo("Europe/Chisinau")).date():
                raise ValueError("Data antrenamentului nu poate fi în viitor.")
        except (ValidationError, ValueError) as error:
            raise HTTPException(
                422, form_errors(error) if isinstance(error, ValidationError) else str(error)
            ) from error
        with sessions.begin() as db:
            db.add(
                ProgressRecord(
                    user_id=user.id,
                    performed_on=entry.performed_on.isoformat(),
                    data=entry.model_dump(mode="json"),
                )
            )
        return RedirectResponse("/progress", 303)

    @app.post("/progress/{entry_id}/delete")
    async def delete_progress(request: Request, entry_id: str):
        user, _ = identity(request)
        csrf_check(request, await request.form())
        with sessions.begin() as db:
            db.delete(owned(db, ProgressRecord, entry_id, user.id))
        return RedirectResponse("/progress", 303)

    @app.get("/nutrition")
    def nutrition(request: Request):
        return render(request, "nutrition.html")
