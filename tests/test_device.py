"""Engine-ul de dispozitiv păstrează validarea și modifică doar viitorul acceptat."""

import importlib.util
import json
import sys
import types
from copy import deepcopy
from pathlib import Path

import pytest

from getfit.domain import UserProfile, WorkoutPlan
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def device():
    spec = importlib.util.spec_from_file_location("device_prepare", ROOT / "device/tools/prepare.py")
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    prepare.OUT.mkdir(parents=True, exist_ok=True)
    prepare.bundle_engine()
    bundle = json.loads((prepare.OUT / "engine.json").read_text())
    replacement = types.ModuleType("replacements")
    exec(bundle["replacements.py"], replacement.__dict__)
    sys.modules["replacements"] = replacement
    engine = types.ModuleType("device_engine_test")
    exec(bundle["device_engine.py"], engine.__dict__)
    yield engine
    del sys.modules["replacements"]


@pytest.fixture(scope="module")
def sample(device):
    profile = UserProfile().model_dump(mode="json")
    choices = device.dispatch({"action": "generate", "payload": {"profile": profile, "seed": 99}})
    program = device.dispatch(
        {
            "action": "start",
            "payload": {"profile": profile, "plan": choices[0]["plan"], "today": "2026-11-02", "id": "test"},
        }
    )
    return profile, choices, program


def call(device, action, **payload):
    return device.dispatch({"action": action, "payload": payload})


def log_for(day, difficulty=5):
    return {
        "performed_on": "2026-11-16",
        "duration_minutes": 40,
        "weight_kg": None,
        "notes": "",
        "exercises": [
            {
                "exercise_id": i["exercise_id"],
                "skipped": False,
                "difficulty": difficulty,
                "notes": "",
                "sets": [
                    {
                        "repetitions": i["repetitions"],
                        "duration_seconds": i["duration_seconds"],
                        "load_kg": None,
                    }
                    for _ in range(i["sets"])
                ],
            }
            for i in day["items"]
        ],
    }


def test_device_reuses_three_valid_distinct_choices(sample):
    profile, choices, _ = sample
    problem = OptimizationProblem(UserProfile.model_validate(profile))
    assert len(choices) == 3
    assert len({json.dumps(c["plan"], sort_keys=True) for c in choices}) == 3
    assert len({tuple(d["weekday"] for d in c["plan"]["days"]) for c in choices}) == 1
    for choice in choices:
        assert not validate(WorkoutPlan.model_validate(choice["plan"]), problem)


def test_device_log_exact_exercises_future_and_duplicate(device, sample):
    _, _, program = deepcopy(sample)
    day = program["weeks"][0]["plan"]["days"][0]
    payload = log_for(day)
    payload["exercises"] = payload["exercises"][:-1]
    with pytest.raises(ValueError, match="exact"):
        call(
            device,
            "log",
            program=program,
            week=1,
            weekday=day["weekday"],
            data=payload,
            id="a",
            today="2026-11-16",
        )
    payload = log_for(day)
    with pytest.raises(ValueError, match="Data"):
        call(
            device,
            "log",
            program=program,
            week=4,
            weekday=day["weekday"],
            data=payload,
            id="a",
            today="2026-11-16",
        )
    log = call(
        device,
        "log",
        program=program,
        week=1,
        weekday=day["weekday"],
        data=payload,
        id="a",
        today="2026-11-16",
    )
    program["logs"].append(log)
    with pytest.raises(ValueError, match="deja"):
        call(
            device,
            "log",
            program=program,
            week=1,
            weekday=day["weekday"],
            data=payload,
            id="b",
            today="2026-11-16",
        )


def test_device_proposal_is_explicit_and_preserves_snapshots(device, sample):
    profile, _, program = deepcopy(sample)
    before = deepcopy(program)
    eid = replaceable(device, program, profile)
    proposal = call(
        device, "propose", program=program, profile=profile, today="2026-11-16", replace_ids=[eid]
    )
    assert program == before
    assert proposal["effective_week"] == 4
    assert proposal["weeks"][:3] == program["weeks"][:3]
    program["proposal"] = proposal
    changed = call(device, "accept", program=program, profile=profile, today="2026-11-16")
    assert changed["version"] == 2
    assert changed["weeks"][:3] == before["weeks"][:3]
    assert changed["history"][0]["weeks"] == before["weeks"]
    assert changed["weeks"][3:] != before["weeks"][3:]
    assert program["version"] == 1


def test_device_rejects_stale_evidence_and_started_week(device, sample):
    profile, _, program = deepcopy(sample)
    eid = replaceable(device, program, profile)
    program["proposal"] = call(
        device, "propose", program=program, profile=profile, today="2026-11-16", replace_ids=[eid]
    )
    with pytest.raises(ValueError, match="început"):
        call(device, "accept", program=program, profile=profile, today="2026-11-23")
    program["reviews"].append({"week": 1, "data": {"notes": "changed"}})
    with pytest.raises(ValueError, match="schimbat"):
        call(device, "accept", program=program, profile=profile, today="2026-11-16")


def test_device_load_adaptation_requires_repeated_completed_evidence(device, sample):
    profile, _, program = deepcopy(sample)
    with pytest.raises(ValueError, match="3 antrenamente"):
        call(device, "propose", program=program, profile=profile, today="2026-11-16")
    for w in (1, 2, 3):
        day = program["weeks"][w - 1]["plan"]["days"][0]
        data = log_for(day)
        program["logs"].append(
            {"id": str(w), "version": 1, "week": w, "weekday": day["weekday"], "snapshot": day, "data": data}
        )
    prop = call(device, "propose", program=program, profile=profile, today="2026-11-16")
    assert prop["changes"]
    assert all("Dificultate medie" in c["reason"] for c in prop["changes"])
    for w in prop["weeks"]:
        assert not validate(
            WorkoutPlan.model_validate(w["plan"]), OptimizationProblem(UserProfile.model_validate(profile))
        )


def test_all_78_recipes_have_real_photos_and_full_text():
    recipes = json.loads((ROOT / "device/web/recipes.json").read_text())
    assert len(recipes) == 78
    for row in recipes:
        assert row["kcal"] > 0 and row["minutes"] > 0
        assert len(row["preparation"]) > 150 and row["ingredients"]
        assert (ROOT / "device/web" / row["image"]).read_bytes().startswith(b"\xff\xd8")


def test_android_has_no_internet_or_auto_backup_permission():
    text = (ROOT / "device/android/AndroidManifest.xml").read_text()
    assert "android.permission.INTERNET" not in text
    assert 'android:allowBackup="false"' in text
    assert 'android:usesCleartextTraffic="false"' in text


def replaceable(device, program, profile):
    for day in program["weeks"][0]["plan"]["days"]:
        for item in day["items"]:
            try:
                call(
                    device,
                    "propose",
                    program=program,
                    profile=profile,
                    today="2026-11-16",
                    replace_ids=[item["exercise_id"]],
                )
                return item["exercise_id"]
            except ValueError:
                pass
    pytest.fail("Fixture without a replaceable exercise")
