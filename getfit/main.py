"""Aplicația GetFit: interfață română și persistență reală."""

import multiprocessing
import os
from collections import defaultdict, deque
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from getfit.catalog import CATALOG
from getfit.db import database
from getfit.web.auth import register_auth
from getfit.web.context import ROOT, render
from getfit.web.profiles import register_profiles
from getfit.web.programs import register_programs
from getfit.web.tracking import register_tracking
from getfit.web.training import register_training


def create_app(database_url: str | None = None, use_processes: bool = True) -> FastAPI:
    url = database_url or os.environ.get("GETFIT_DATABASE_URL", "sqlite:///var/getfit.db")
    engine, sessions = database(url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Inițializarea este o comandă separată; o DB lipsă este un mesaj clar.
        with engine.connect() as connection:
            try:
                connection.execute(text("SELECT count(*) FROM users"))
                if connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() != "0002":
                    raise RuntimeError("Schema necesită actualizare.")
            except Exception as error:
                raise RuntimeError("Inițializează baza de date: uv run python -m scripts.init_db") from error
        app.state.pool = (
            ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))
            if use_processes
            else None
        )
        yield
        if app.state.pool:
            app.state.pool.shutdown(wait=True, cancel_futures=True)
        engine.dispose()

    app = FastAPI(title="GetFit", version="0.1.0", lifespan=lifespan)
    app.state.sessions = sessions
    app.state.engine = engine
    app.state.secure = os.environ.get("GETFIT_COOKIE_SECURE", "false").lower() == "true"
    app.state.attempts = defaultdict(deque)
    app.state.active_users = set()
    app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")
    app.mount(
        "/exercises",
        StaticFiles(directory=str(ROOT.parent / "device" / "web" / "exercises")),
        name="exercise-media",
    )

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'"
        )
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request, error):
        if error.status_code == 401 and request.method == "GET" and not request.url.path.startswith("/api/"):
            return RedirectResponse("/login", 303)
        if request.url.path.startswith("/api/") or request.url.path.startswith("/health/"):
            return JSONResponse({"error": {"message": error.detail}}, status_code=error.status_code)
        return render(
            request, "error.html", status_code=error.status_code, message=error.detail, code=error.status_code
        )

    @app.get("/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        with sessions() as db:
            version = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            count = db.execute(text("SELECT count(*) FROM exercises")).scalar_one()
            if version != "0002" or count != len(CATALOG):
                raise HTTPException(503, "Schema sau catalogul nu sunt pregătite.")
        return {"status": "ready", "catalog_exercises": count, "schema": version}

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        return render(request, "home.html", catalog_count=len(CATALOG))

    register_auth(app)
    register_profiles(app)
    register_training(app)
    register_tracking(app)
    register_programs(app)
    return app


app = create_app()
