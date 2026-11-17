"""Agregare cu statistici cunoscute, validare lot și grafice reale."""

from copy import deepcopy

import pytest

from getfit.benchmark import plots, summarize
from getfit.domain import UserProfile
from getfit.services import generate
from scripts.init_db import initialize


@pytest.fixture
def rows():
    base = generate(UserProfile().model_dump(mode="json"), "SA", {"evaluation_budget": 1}, 1)[0]
    output = []
    # Fixture sintetică exclusiv pentru verificarea statisticilor, nu rezultat experimental.
    for seed, score in ((1, 70), (2, 80), (3, 90)):
        row = deepcopy(base)
        row.update(seed=seed, best_score=score)
        output.append(row)
    return output


def test_statistics_known_values(rows):
    row = summarize(rows).iloc[0]
    assert row["mean"] == row["median"] == 80
    assert row["std"] == 10
    assert row["iqr"] == 10
    assert row["success_rate"] == 1


def test_lot_rejects_duplicates_and_mismatched_inputs(rows):
    with pytest.raises(ValueError, match="duplicate"):
        summarize([rows[0], rows[0]])
    rows[1]["problem_fingerprint"] = "other-catalog"
    with pytest.raises(ValueError, match="incompatibil"):
        summarize(rows)


def test_lot_rejects_budget_and_config_changes(rows):
    rows[1]["configuration"]["evaluation_budget"] = 2
    with pytest.raises(ValueError, match="bugete"):
        summarize(rows)
    rows[1]["configuration"]["evaluation_budget"] = 1
    rows[1]["configuration"]["initial_temperature"] = 12
    with pytest.raises(ValueError, match="configurații"):
        summarize(rows)


def test_lot_rejects_unbalanced_seeds(rows):
    other = deepcopy(rows[0])
    other["algorithm_name"] = "TS"
    with pytest.raises(ValueError, match="seed-uri"):
        summarize([*rows, other])


def test_missing_scores_and_single_sample_not_zero_std(rows):
    row = summarize(rows[:1]).iloc[0]
    assert row["std"] != row["std"]  # NaN, nu o stabilitate perfectă inventată.
    rows[0].update(best_score=None, best_plan=None, status="no_feasible_found")
    summary = summarize(rows).iloc[0]
    assert summary["valid"] == 2
    assert summary["success_rate"] == pytest.approx(2 / 3)


def test_real_run_graphs(tmp_path):
    rows = generate(UserProfile().model_dump(mode="json"), "all", {"evaluation_budget": 2}, 3)
    plots(rows, tmp_path)
    assert {p.name for p in tmp_path.iterdir()} == {"convergence.png", "time.png", "memory.png", "scores.png"}
    assert all(p.read_bytes().startswith(b"\x89PNG") for p in tmp_path.iterdir())


def test_seed_idempotent(tmp_path, monkeypatch):
    monkeypatch.delenv("GETFIT_DATABASE_URL", raising=False)
    url = f"sqlite:///{tmp_path / 'init.db'}"
    assert initialize(url) == 74
    assert initialize(url) == 0
