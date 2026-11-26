"""Fluxuri funcționale, validare, persistență și izolarea conturilor."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from conftest import csrf, profile_form
from sqlalchemy import select

from getfit.db import AuthSession, PlanRecord, ProgressRecord, RunRecord, User


def test_public_pages_and_health(client):
    for path in ("/", "/exercises", "/nutrition", "/login", "/register", "/health/live", "/health/ready"):
        assert client.get(path).status_code == 200
    ready = client.get("/health/ready").json()
    assert ready["catalog_exercises"] == 47
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_registration_password_hash_session_and_logout(account):
    with account.app.state.sessions() as db:
        user = db.scalar(select(User))
        assert user.password_hash.startswith("$argon2id$")
        session = db.scalar(select(AuthSession))
        assert session.token_hash != account.cookies.get("getfit_session")
    assert "HttpOnly" in str(account.cookies) or account.cookies.get("getfit_session")
    token = csrf(account.get("/profile"))
    account.post("/logout", data={"csrf": token})
    assert account.get("/dashboard", follow_redirects=False).status_code == 303
    page = account.get("/login")
    assert (
        account.post(
            "/login",
            data={"csrf": csrf(page), "email": "student@example.com", "password": "A-test-password-42"},
        ).url.path
        == "/dashboard"
    )


def test_csrf_rejected_for_auth_and_profile(account):
    assert account.post("/profile", data={"age": 25}).status_code == 403
    assert account.post("/logout", data={"csrf": "wrong"}).status_code == 403
    assert (
        account.post(
            "/login", data={"email": "student@example.com", "password": "A-test-password-42"}
        ).status_code
        == 403
    )


def test_profile_validation_and_revision(account):
    page = account.get("/profile")
    bad = profile_form(page, frequency="4")
    assert account.post("/profile", data=bad).status_code == 422
    assert account.post("/profile", data=profile_form(page)).status_code == 200
    assert account.post("/profile", data=profile_form(page)).status_code == 409
    assert "Condiție fizică" in account.get("/dashboard").text


def test_complete_generation_save_export_progress_and_delete(account):
    account.post("/profile", data=profile_form(account.get("/profile")))
    response = account.post("/generate", data={"csrf": csrf(account.get("/generate"))})
    assert response.status_code == 200
    assert "Trei moduri de a începe" in response.text
    assert "Cum a evoluat căutarea" not in response.text
    assert "Simulated Annealing" not in response.text
    run_id = response.url.path.split("/")[-1]
    payload = account.get(f"/api/v1/runs/{run_id}").json()
    assert len(payload["results"]) == 3
    assert all("source" not in r for r in payload["results"])
    program = account.post(f"/runs/{run_id}/save", data={"csrf": csrf(response), "variant": "0"})
    assert program.status_code == 200
    assert program.url.path.startswith("/programs/")
    with account.app.state.sessions() as db:
        saved = db.scalar(select(PlanRecord))
        plan_id = saved.id
    snapshot = account.get(f"/plans/{plan_id}/export").json()
    assert snapshot["result"]["best_plan"] == payload["results"][0]["plan"]
    csv = account.get(f"/plans/{plan_id}/export?format=csv")
    assert "Încălzire:" in csv.text and "Serii" in csv.text
    duplicate = account.post(f"/runs/{run_id}/save", data={"csrf": csrf(program), "variant": "0"})
    assert duplicate.url.path == program.url.path
    response = account.post(
        "/progress",
        data={
            "csrf": csrf(program),
            "performed_on": "2026-01-01",
            "duration_minutes": "30",
            "effort": "6",
            "weight_kg": "74.5",
            "notes": "O sesiune reușită",
        },
    )
    assert "74.5" in response.text and "<svg" in response.text
    with account.app.state.sessions() as db:
        assert db.get(PlanRecord, plan_id).snapshot == snapshot
        entry_id = db.scalar(select(ProgressRecord)).id
    account.post(f"/plans/{plan_id}/delete", data={"csrf": csrf(response)})
    assert account.get(f"/plans/{plan_id}").status_code == 404
    assert account.get(program.url.path).status_code == 200
    assert "O sesiune reușită" in account.get("/progress").text
    account.post(f"/progress/{entry_id}/delete", data={"csrf": csrf(response)})
    assert "Nicio sesiune încă" in account.get("/progress").text


def test_risk_blocks_generation_and_bad_seed_is_validation_error(account):
    account.post("/profile", data=profile_form(account.get("/profile"), risk_flag="on"))
    page = account.get("/generate")
    assert "riscuri" in page.text
    assert (
        account.post(
            "/generate", data={"csrf": csrf(page), "algorithm": "SA", "budget": "3", "seed": "42"}
        ).status_code
        == 422
    )


def test_other_account_cannot_read_run_or_plan(account):
    with account.app.state.sessions.begin() as db:
        owner = db.scalar(select(User))
        run = RunRecord(user_id=owner.id, profile={}, results=[])
        db.add(run)
        db.flush()
        plan = PlanRecord(user_id=owner.id, run_id=run.id, algorithm="SA", name="Privat", snapshot={})
        db.add(plan)
        db.flush()
        run_id, plan_id = run.id, plan.id
    token = csrf(account.get("/profile"))
    account.post("/logout", data={"csrf": token})
    page = account.get("/register")
    account.post(
        "/register",
        data={
            "csrf": csrf(page),
            "email": "other@example.com",
            "password": "Another-test-password",
            "confirm_password": "Another-test-password",
        },
    )
    for path in (
        f"/runs/{run_id}",
        f"/api/v1/runs/{run_id}",
        f"/plans/{plan_id}",
        f"/plans/{plan_id}/export",
    ):
        assert account.get(path).status_code == 404
    token = csrf(account.get("/dashboard"))
    assert account.post(f"/plans/{plan_id}/delete", data={"csrf": token}).status_code == 404


def test_progress_future_and_xss_escaped(account):
    tomorrow = (datetime.now(ZoneInfo("Europe/Chisinau")) + timedelta(days=1)).date().isoformat()
    page = account.get("/progress")
    assert (
        account.post(
            "/progress",
            data={"csrf": csrf(page), "performed_on": tomorrow, "duration_minutes": "30", "effort": "5"},
        ).status_code
        == 422
    )
    response = account.post(
        "/progress",
        data={
            "csrf": csrf(page),
            "performed_on": "2026-01-01",
            "duration_minutes": "30",
            "effort": "5",
            "notes": "<script>alert(1)</script>",
        },
    )
    assert "<script>alert(1)</script>" not in response.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in response.text


def test_login_rate_limit(client):
    token = csrf(client.get("/login"))
    for _ in range(5):
        assert (
            client.post(
                "/login", data={"csrf": token, "email": "absent@example.com", "password": "wrong"}
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/login", data={"csrf": token, "email": "absent@example.com", "password": "wrong"}
        ).status_code
        == 429
    )


def test_pages_reference_versioned_styles_and_scripts(client):
    import re

    page = client.get("/")
    for name in ["app.css", "app.js", "favicon.svg"]:
        match = re.search(r"/static/" + re.escape(name) + r"\?v=[a-f0-9]{16}", page.text)
        assert match, name
        response = client.get(match.group())
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-cache"
    assert page.headers["cache-control"] == "no-store"


def test_asset_address_changes_when_file_content_changes(tmp_path, monkeypatch):
    from getfit.web import context

    (tmp_path / "static").mkdir()
    path = tmp_path / "static" / "app.css"
    path.write_text("body{background:#101422}")
    monkeypatch.setattr(context, "ROOT", tmp_path)
    old_url = context.asset_url("app.css")
    path.write_text("body{background:#FFFFFF}")
    assert context.asset_url("app.css") != old_url
