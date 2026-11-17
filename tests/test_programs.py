"""Program choice, persistent set logs, real adaptation and non-destructive migration."""

from copy import deepcopy
from datetime import timedelta
from random import Random

import pytest
from alembic import command
from alembic.config import Config
from conftest import csrf, profile_form
from pydantic import ValidationError
from sqlalchemy import select, text

from getfit.catalog import BY_ID
from getfit.consumer import ExerciseLog, LoggedSet, generate_choices, scheduled_date, today
from getfit.db import (
    ActiveProgram,
    AdaptationProposal,
    ProfileRecord,
    ProgramVersion,
    RunRecord,
    TrainingProgram,
    User,
    WorkoutLog,
    database,
)
from getfit.domain import UserProfile, WorkoutPlan
from getfit.optimization.constraints import validate
from getfit.optimization.construction import construct
from getfit.optimization.problem import OptimizationProblem, make_day, options
from getfit.presentation import describe
from scripts.init_db import initialize


def make_program(account, started_days_ago=14):
    account.post("/profile", data=profile_form(account.get("/profile")))
    profile = UserProfile(environment="home", equipment=frozenset({"dumbbells"}))
    items = [options(BY_ID[e], profile)[0] for e in ["db_floor_press", "db_row"]]
    plan = WorkoutPlan(days=tuple(make_day(d, items, profile) for d in [0, 2, 4]))
    assert not validate(plan, OptimizationProblem(profile))
    with account.app.state.sessions.begin() as db:
        user = db.scalar(select(User))
        db.get(ProfileRecord, user.id).data = profile.model_dump(mode="json")
        run = RunRecord(
            user_id=user.id,
            profile=profile.model_dump(mode="json"),
            results=[{"source": "SA", "plan": plan.model_dump(mode="json"), "days": describe(plan)}],
        )
        db.add(run)
        db.flush()
        run_id = run.id
    response = account.post(
        f"/runs/{run_id}/save", data={"csrf": csrf(account.get("/dashboard")), "variant": "0"}
    )
    assert response.status_code == 200, response.text
    pid = response.url.path.rsplit("/", 1)[-1]
    with account.app.state.sessions.begin() as db:
        program = db.get(TrainingProgram, pid)
        program.starts_on = (today() - timedelta(days=started_days_ago)).isoformat()
    return pid


def log_data(account, pid, week=1, weekday=0, difficulty=5, amount=None, load=20):
    page = account.get(f"/programs/{pid}/workouts/{week}/{weekday}")
    assert page.status_code == 200
    with account.app.state.sessions() as db:
        program = db.get(TrainingProgram, pid)
        version = db.scalar(
            select(ProgramVersion).where(
                ProgramVersion.program_id == pid, ProgramVersion.number == program.current_version
            )
        )
        plan = WorkoutPlan.model_validate(version.weeks[week - 1]["plan"])
        day = next(d for d in plan.days if d.weekday == weekday)
        data = {
            "csrf": csrf(page),
            "version": str(version.number),
            "performed_on": scheduled_date(program.starts_on, week, weekday).isoformat(),
            "duration_minutes": "30",
            "weight_kg": "75.1",
            "notes": "Date sintetice",
        }
        for i, item in enumerate(day.items):
            data[f"difficulty_{i}"] = str(difficulty)
            for n in range(item.sets):
                data[f"set_{i}_{n}_done"] = "on"
                data[f"set_{i}_{n}_amount"] = str(amount or item.repetitions or item.duration_seconds)
                if BY_ID[item.exercise_id].equipment:
                    data[f"set_{i}_{n}_load"] = str(load)
    return data


def record(account, pid, week=1, weekday=0, **kwargs):
    data = log_data(account, pid, week, weekday, **kwargs)
    response = account.post(f"/programs/{pid}/workouts/{week}/{weekday}", data=data)
    assert response.status_code == 200, response.text
    return response


def test_variants_same_schedule_distinct_exercises(monkeypatch):
    profile = UserProfile(availability=tuple({"weekday": d, "minutes": 30} for d in range(5)))

    # Force identical optimizer output: the consumer layer must diversify exercise combinations.
    def identical(data, *args):
        p = construct(OptimizationProblem(UserProfile.model_validate(data)), Random(2)).model_dump(
            mode="json"
        )
        return [{"algorithm_name": a, "best_plan": p} for a in ("SA", "TS", "ACO")]

    monkeypatch.setattr("getfit.consumer.generate", identical)
    results = generate_choices(profile.model_dump(mode="json"), 12)
    plans = [WorkoutPlan.model_validate(r["plan"]) for r in results]
    assert len({tuple(d.weekday for d in p.days) for p in plans}) == 1
    assert (
        len(
            {tuple((d.weekday, tuple(sorted(i.exercise_id for i in d.items))) for d in p.days) for p in plans}
        )
        == 3
    )
    assert all(not validate(p, OptimizationProblem(profile)) for p in plans)


def test_choice_starts_eight_weeks_and_keeps_one_current(account):
    pid = make_program(account)
    payload = account.get(f"/api/v1/programs/{pid}").json()
    assert payload["duration_weeks"] == 8 and len(payload["weeks"]) == 8
    with account.app.state.sessions() as db:
        assert db.scalar(select(ActiveProgram)).program_id == pid
        assert db.scalar(select(ProgramVersion)).number == 1
    assert account.get("/program").url.path == f"/programs/{pid}"
    assert account.get(f"/programs/{pid}?week=9").status_code == 404
    assert "algoritm" not in account.get(f"/programs/{pid}").text.lower()


def test_set_logging_duplicate_future_and_stale_form(account):
    pid = make_program(account)
    data = log_data(account, pid)
    response = account.post(f"/programs/{pid}/workouts/1/0", data=data)
    assert "20.0 kg" in response.text
    assert "Dificultate 5/10" in response.text
    assert account.post(f"/programs/{pid}/workouts/1/0", data=data).status_code == 409
    with account.app.state.sessions() as db:
        log = db.scalar(select(WorkoutLog))
        assert len(log.data["exercises"][0]["sets"]) == 2
        assert log.data["weight_kg"] == 75.1
    data = log_data(account, pid, weekday=2)
    data["version"] = "0"
    assert account.post(f"/programs/{pid}/workouts/1/2", data=data).status_code == 409
    assert account.get(f"/programs/{pid}/workouts/8/0").status_code == 422


def test_record_validation_skips_and_unit_rules(account):
    pid = make_program(account)
    data = log_data(account, pid)
    data["set_0_0_load"] = "nan"
    assert account.post(f"/programs/{pid}/workouts/1/0", data=data).status_code == 422
    data = log_data(account, pid)
    data["skip_0"] = "on"
    response = account.post(f"/programs/{pid}/workouts/1/0", data=data)
    assert response.status_code == 200 and "OMIS" in response.text
    with pytest.raises(ValidationError):
        ExerciseLog(exercise_id="plank", difficulty=5, sets=(LoggedSet(repetitions=10),))
    with pytest.raises(ValidationError):
        ExerciseLog(exercise_id="pushup", difficulty=5, sets=(LoggedSet(repetitions=10, load_kg=5),))


def test_recommendation_requires_history_and_explicit_acceptance(account):
    pid = make_program(account)
    token = csrf(account.get(f"/programs/{pid}"))
    assert account.post(f"/programs/{pid}/recommend", data={"csrf": token}).status_code == 422
    for d in [0, 2, 4]:
        record(account, pid, weekday=d)
    with account.app.state.sessions() as db:
        assert db.scalar(select(AdaptationProposal).where(AdaptationProposal.status == "pending")) is not None
        old = deepcopy(db.scalar(select(ProgramVersion)).weeks)
        original_log = deepcopy(db.scalar(select(WorkoutLog)).snapshot)
    response = account.post(f"/programs/{pid}/recommend", data={"csrf": token})
    assert response.status_code == 200, response.text
    with account.app.state.sessions() as db:
        proposal = db.scalar(select(AdaptationProposal))
        proposal_id = proposal.id
        assert proposal.status == "pending"
        assert db.get(TrainingProgram, pid).current_version == 1
        assert db.scalar(select(ProgramVersion)).weeks == old
        assert all("kg" in c["after"] for c in proposal.changes)
    response = account.post(f"/proposals/{proposal_id}/accept", data={"csrf": token})
    assert response.status_code == 200, response.text
    with account.app.state.sessions() as db:
        assert db.get(TrainingProgram, pid).current_version == 2
        versions = db.scalars(select(ProgramVersion).order_by(ProgramVersion.number)).all()
        assert versions[0].weeks == old
        assert versions[1].weeks[:3] == old[:3]  # Starts 14 days ago: change from week 4.
        assert versions[1].weeks[3]["loads"]
        assert db.scalar(select(WorkoutLog)).snapshot == original_log
    assert account.post(f"/proposals/{proposal_id}/accept", data={"csrf": token}).status_code == 409


def test_incomplete_sets_do_not_trigger_load_increase(account):
    pid = make_program(account)
    for d in [0, 2, 4]:
        record(account, pid, weekday=d, amount=1, difficulty=3)
    response = account.post(f"/programs/{pid}/recommend", data={"csrf": csrf(account.get("/dashboard"))})
    assert response.status_code == 422


def test_replacement_and_rejection_preserve_program(account):
    pid = make_program(account)
    token = csrf(account.get(f"/programs/{pid}"))
    response = account.post(
        f"/programs/{pid}/recommend", data={"csrf": token, "replace_ids": "db_floor_press"}
    )
    assert response.status_code == 200, response.text
    with account.app.state.sessions() as db:
        proposal = db.scalar(select(AdaptationProposal))
        proposal_id = proposal.id
        old = deepcopy(db.scalar(select(ProgramVersion)).weeks)
        assert proposal.changes[0]["after"] and "Alternativă pentru" not in proposal.changes[0]["after"]
        assert all(
            "db_floor_press" not in {i["exercise_id"] for d in w["plan"]["days"] for i in d["items"]}
            for w in proposal.weeks[3:]
        )
    account.post(f"/proposals/{proposal_id}/reject", data={"csrf": token})
    with account.app.state.sessions() as db:
        assert db.scalar(select(ProgramVersion)).weeks == old
        assert db.get(TrainingProgram, pid).current_version == 1


def test_review_and_ownership_and_csrf(account):
    pid = make_program(account)
    record(account, pid)
    token = csrf(account.get(f"/programs/{pid}"))
    response = account.post(
        f"/programs/{pid}/review/1",
        data={"csrf": token, "satisfaction": "3", "workload": "hard", "notes": "<script>test</script>"},
    )
    assert response.status_code == 200 and "&lt;script&gt;" in response.text
    assert account.post(f"/programs/{pid}/recommend", data={}).status_code == 403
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
    token = csrf(account.get("/profile"))
    for path in [f"/programs/{pid}", f"/api/v1/programs/{pid}", f"/programs/{pid}/workouts/1/0"]:
        assert account.get(path).status_code == 404
    assert (
        account.post(
            f"/programs/{pid}/recommend", data={"csrf": token, "replace_ids": "db_floor_press"}
        ).status_code
        == 404
    )


def test_migration_preserves_legacy_data(tmp_path):
    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["explicit_url"] = url
    command.upgrade(config, "0001")
    engine, _ = database(url)
    with engine.begin() as db:
        db.execute(text("INSERT INTO users VALUES ('u','legacy@example.com','hash','2026-01-01')"))
        db.execute(
            text("INSERT INTO progress VALUES ('p','u','2026-01-01',:data)"),
            {"data": '{"weight_kg":75,"duration_minutes":30,"effort":5,"notes":"istoric"}'},
        )
    initialize(url)
    initialize(url)
    with engine.connect() as db:
        assert db.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0002"
        assert db.execute(text("SELECT email FROM users")).scalar_one() == "legacy@example.com"
        assert "istoric" in db.execute(text("SELECT data FROM progress")).scalar_one()
    engine.dispose()


def test_changed_evidence_invalidates_unaccepted_recommendation(account):
    pid = make_program(account)
    for d in [0, 2, 4]:
        record(account, pid, weekday=d)
    token = csrf(account.get(f"/programs/{pid}"))
    assert account.post(f"/programs/{pid}/recommend", data={"csrf": token}).status_code == 200
    with account.app.state.sessions() as db:
        proposal_id = db.scalar(select(AdaptationProposal)).id
    assert (
        account.post(
            f"/programs/{pid}/review/1",
            data={"csrf": token, "satisfaction": "2", "workload": "hard", "time_fit": "on"},
        ).status_code
        == 200
    )
    response = account.post(f"/proposals/{proposal_id}/accept", data={"csrf": token})
    assert response.status_code == 409
    with account.app.state.sessions() as db:
        assert db.get(TrainingProgram, pid).current_version == 1


def test_profile_change_invalidates_proposal_and_weight_is_optional(account):
    pid = make_program(account)
    token = csrf(account.get(f"/programs/{pid}"))
    assert (
        account.post(
            f"/programs/{pid}/recommend", data={"csrf": token, "replace_ids": "db_floor_press"}
        ).status_code
        == 200
    )
    with account.app.state.sessions.begin() as db:
        proposal_id = db.scalar(select(AdaptationProposal)).id
        record = db.scalar(select(ProfileRecord))
        record.data = {**record.data, "age": 26}
    assert account.post(f"/proposals/{proposal_id}/accept", data={"csrf": token}).status_code == 409
    assert UserProfile(weight_kg=None).weight_kg is None


def test_future_start_allows_replacement_from_week_one(account):
    pid = make_program(account, started_days_ago=-7)
    token = csrf(account.get(f"/programs/{pid}"))
    assert (
        account.post(
            f"/programs/{pid}/recommend", data={"csrf": token, "replace_ids": "db_floor_press"}
        ).status_code
        == 200
    )
    with account.app.state.sessions() as db:
        proposal = db.scalar(select(AdaptationProposal))
        assert proposal.effective_week == 1
        proposal_id = proposal.id
    assert account.post(f"/proposals/{proposal_id}/accept", data={"csrf": token}).status_code == 200


def test_recommendation_is_shown_automatically_after_relevant_workouts(account):
    pid = make_program(account)
    for d in [0, 2]:
        record(account, pid, weekday=d)
    with account.app.state.sessions() as db:
        assert db.scalar(select(AdaptationProposal)) is None
    response = record(account, pid, weekday=4)
    assert "Ai o propunere de ajustare" in response.text
    with account.app.state.sessions() as db:
        assert db.scalar(select(AdaptationProposal)).status == "pending"
        assert db.get(TrainingProgram, pid).current_version == 1


def test_optional_recommendation_never_discards_last_week_log(account):
    pid = make_program(account, started_days_ago=55)
    response = record(account, pid, week=8, weekday=0)
    assert response.status_code == 200
    with account.app.state.sessions() as db:
        assert db.scalar(select(WorkoutLog)).week == 8
        assert db.scalar(select(AdaptationProposal)) is None


def test_high_difficulty_can_reduce_sets_without_recorded_external_load(account):
    pid = make_program(account)
    with account.app.state.sessions.begin() as db:
        version = db.scalar(select(ProgramVersion))
        weeks = deepcopy(version.weeks)
        for week in weeks:
            for day in week["plan"]["days"]:
                for item in day["items"]:
                    item["sets"] = 3
        version.weeks = weeks
    for d in [0, 2, 4]:
        record(account, pid, weekday=d, difficulty=9, load="")
    with account.app.state.sessions() as db:
        proposal = db.scalar(select(AdaptationProposal).where(AdaptationProposal.status == "pending"))
        assert proposal is not None
        assert all("2 serii" in change["after"] for change in proposal.changes)
        assert db.get(TrainingProgram, pid).current_version == 1
