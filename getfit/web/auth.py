"""Rute GetFit: auth."""

import secrets
import time

from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import delete, select

from getfit.db import AuthSession, User
from getfit.web.context import PASSWORDS, Registration, csrf_check, digest, render


def register_auth(app: FastAPI) -> None:
    sessions = app.state.sessions

    @app.get("/register", response_class=HTMLResponse)
    @app.get("/login", response_class=HTMLResponse)
    def auth_page(request: Request):
        return render(request, "auth.html", register=request.url.path == "/register", error=None)

    @app.post("/register")
    @app.post("/login")
    async def authenticate(request: Request):
        form = await request.form()
        csrf_check(request, form, authenticated=False)
        register = request.url.path == "/register"
        email = str(form.get("email", "")).strip().lower()
        password = str(form.get("password", ""))
        key = (request.client.host if request.client else "local", email)
        now = time.monotonic()
        # Expirăm cheile vechi, pentru ca registrul să nu crească nelimitat.
        for old_key in list(app.state.attempts):
            queue = app.state.attempts[old_key]
            while queue and queue[0] < now - 60:
                queue.popleft()
            if not queue:
                del app.state.attempts[old_key]
        attempts = app.state.attempts[key]
        ip_total = sum(len(q) for k, q in app.state.attempts.items() if k[0] == key[0])
        if len(attempts) >= 5 or ip_total >= 30:
            raise HTTPException(429, "Prea multe încercări. Așteaptă un minut.")
        attempts.append(now)
        error = None
        with sessions.begin() as db:
            user = db.scalar(select(User).where(User.email == email))
            if register:
                try:
                    Registration(email=email, password=password)
                    if password != str(form.get("confirm_password", "")):
                        error = "Parolele nu coincid."
                    elif user:
                        error = "Acest e-mail este deja înregistrat."
                    else:
                        user = User(email=email, password_hash=PASSWORDS.hash(password))
                        db.add(user)
                        db.flush()
                except ValidationError:
                    error = "Introdu un e-mail valid și o parolă de 12–128 de caractere."
            else:
                try:
                    if not user or len(password) > 128 or not PASSWORDS.verify(user.password_hash, password):
                        error = "E-mail sau parolă incorectă."
                except (VerificationError, InvalidHashError):
                    error = "E-mail sau parolă incorectă."
            if error:
                return render(
                    request, "auth.html", status_code=422 if register else 401, register=register, error=error
                )
            token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            old_token = request.cookies.get("getfit_session")
            if old_token:
                db.execute(delete(AuthSession).where(AuthSession.token_hash == digest(old_token)))
            db.execute(delete(AuthSession).where(AuthSession.expires_at < int(time.time())))
            db.add(
                AuthSession(
                    token_hash=digest(token), user_id=user.id, csrf=csrf, expires_at=int(time.time()) + 43200
                )
            )
        response = RedirectResponse("/profile" if register else "/dashboard", 303)
        response.set_cookie(
            "getfit_session", token, max_age=43200, httponly=True, samesite="lax", secure=app.state.secure
        )
        response.delete_cookie("getfit_csrf")
        return response

    @app.post("/logout")
    async def logout(request: Request):
        csrf_check(request, await request.form())
        with sessions.begin() as db:
            db.execute(
                delete(AuthSession).where(
                    AuthSession.token_hash == digest(request.cookies.get("getfit_session", ""))
                )
            )
        response = RedirectResponse("/", 303)
        response.delete_cookie("getfit_session")
        return response
