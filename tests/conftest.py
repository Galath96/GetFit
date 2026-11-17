"""Date sintetice și baze temporare; fără acces la DB utilizatorului."""

import re

import pytest
from fastapi.testclient import TestClient

from getfit.domain import UserProfile
from getfit.main import create_app
from getfit.optimization.problem import OptimizationProblem
from scripts.init_db import initialize


@pytest.fixture
def problem():
    return OptimizationProblem(UserProfile())


def csrf(response) -> str:
    return re.search(r'name="csrf" value="([^"]+)"', response.text).group(1)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("GETFIT_DATABASE_URL", raising=False)
    url = f"sqlite:///{tmp_path / 'test.db'}"
    initialize(url)
    app = create_app(url, use_processes=False)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def account(client):
    token = csrf(client.get("/register"))
    response = client.post(
        "/register",
        data={
            "csrf": token,
            "email": "student@example.com",
            "password": "A-test-password-42",
            "confirm_password": "A-test-password-42",
        },
    )
    assert response.status_code == 200
    return client


def profile_form(response, **overrides):
    data = {
        "csrf": csrf(response),
        "revision": "0",
        "age": "25",
        "sex": "unspecified",
        "weight_kg": "75",
        "height_cm": "175",
        "goal": "general",
        "level": "1",
        "frequency": "3",
        "days": ["0", "2", "4"],
        "minutes_0": "30",
        "minutes_2": "30",
        "minutes_4": "30",
        "environment": "bodyweight",
    }
    data.update(overrides)
    return data
