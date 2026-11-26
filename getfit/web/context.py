"""Context de șabloane, sesiuni, CSRF și acces la datele contului."""

import hashlib
import secrets
import time
from pathlib import Path

from argon2 import PasswordHasher
from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr, Field, ValidationError

from getfit.db import AuthSession, ProfileRecord, User
from getfit.domain import (
    COMPONENTS,
    DAYS,
    ENVIRONMENTS,
    EQUIPMENT,
    GOALS,
    LEVELS,
    LIMITATIONS,
    MUSCLES,
    UserProfile,
)
from getfit.services import ALGORITHM_NAMES

ROOT = Path(__file__).resolve().parents[1]
PASSWORDS = PasswordHasher()
TEMPLATES = Jinja2Templates(directory=str(ROOT / "templates"))


def asset_url(name: str) -> str:
    """Content versions keep cached assets from an older installation separate."""
    if name not in {"app.css", "app.js", "favicon.svg", "exercise-media.mjs", "exercise-media.css"}:
        raise ValueError("Resursă statică necunoscută.")
    version = hashlib.sha256((ROOT / "static" / name).read_bytes()).hexdigest()[:16]
    return f"/static/{name}?v={version}"


TEMPLATES.env.globals.update(
    asset_url=asset_url,
    days=DAYS,
    goals=GOALS,
    environments=ENVIRONMENTS,
    levels=LEVELS,
    equipment_labels=EQUIPMENT,
    muscles=MUSCLES,
    limitations=LIMITATIONS,
    algorithms=ALGORITHM_NAMES,
    component_labels=COMPONENTS,
)


class Registration(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def identity(request: Request, required: bool = True):
    token = request.cookies.get("getfit_session", "")
    with request.app.state.sessions() as db:
        auth = db.get(AuthSession, digest(token)) if token else None
        if auth and auth.expires_at > time.time():
            user = db.get(User, auth.user_id)
            if user:
                return user, auth.csrf
    if required:
        raise HTTPException(401, "Autentifică-te pentru a continua.")
    return None, None


def csrf_check(request: Request, form, authenticated: bool = True) -> None:
    expected = identity(request)[1] if authenticated else request.cookies.get("getfit_csrf", "")
    supplied = str(form.get("csrf", ""))
    if not expected or not secrets.compare_digest(expected, supplied):
        raise HTTPException(403, "Formular expirat. Reîncarcă pagina și încearcă din nou.")


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    user, csrf = identity(request, required=False)
    csrf = csrf or request.cookies.get("getfit_csrf") or secrets.token_urlsafe(32)
    response = TEMPLATES.TemplateResponse(
        request=request,
        name=template,
        context={"user": user, "csrf": csrf, **context},
        status_code=status_code,
    )
    response.headers["Cache-Control"] = "no-store"
    if user is None:
        response.set_cookie(
            "getfit_csrf", csrf, httponly=True, samesite="strict", secure=request.app.state.secure
        )
    return response


def profile_for(request: Request, user_id: str) -> UserProfile | None:
    with request.app.state.sessions() as db:
        record = db.get(ProfileRecord, user_id)
        return UserProfile.model_validate(record.data) if record else None


def owned(db, model, record_id: str, user_id: str):
    record = db.get(model, record_id)
    if record is None or record.user_id != user_id:
        raise HTTPException(404, "Înregistrarea nu există.")
    return record


def form_errors(error: ValidationError) -> str:
    return " ".join(
        f"{' → '.join(map(str, e['loc'])) or 'Profil'}: {e['msg'].removeprefix('Value error, ')}"
        for e in error.errors()
    )
