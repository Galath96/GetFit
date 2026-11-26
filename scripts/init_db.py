"""Inițializează schema și catalogul; poate fi rulat din nou fără dubluri."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config

from getfit.catalog import CATALOG, CATALOG_VERSION, RETIRED
from getfit.db import ExerciseRecord, database
from getfit.domain import canonical

ROOT = Path(__file__).resolve().parents[1]


def initialize(url: str | None = None) -> int:
    url = url or os.environ.get("GETFIT_DATABASE_URL", "sqlite:///var/getfit.db")
    engine, sessions = database(url)
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["explicit_url"] = url
    command.upgrade(config, "head")
    count = 0
    try:
        with sessions.begin() as session:
            for exercise in CATALOG:
                existing = session.get(ExerciseRecord, exercise.id)
                data = exercise.model_dump(mode="json")
                # Comparăm structuri canonice pentru mulțimi serializate.
                if existing:
                    from getfit.domain import Exercise

                    old = Exercise.model_validate(existing.data)
                    if (
                        existing.catalog_version == "demo-1"
                        and CATALOG_VERSION == "media-1"
                        and canonical(
                            old.model_copy(update={"video": exercise.video, "image": exercise.image})
                        )
                        == canonical(exercise)
                    ):
                        existing.catalog_version = CATALOG_VERSION
                        existing.data = data
                    elif existing.catalog_version != CATALOG_VERSION or canonical(old) != canonical(exercise):
                        raise RuntimeError(
                            f"Catalog modificat pentru {exercise.id}; este necesară o migrare explicită."
                        )
                else:
                    session.add(
                        ExerciseRecord(
                            id=exercise.id, name=exercise.name, catalog_version=CATALOG_VERSION, data=data
                        )
                    )
                    count += 1
            # Explicit migration of the old catalog only. Program and log JSON snapshots
            # remain intact and can still be read through the archived definitions.
            for eid, exercise in RETIRED.items():
                existing = session.get(ExerciseRecord, eid)
                if existing and existing.catalog_version == "demo-1":
                    from getfit.domain import Exercise

                    if canonical(Exercise.model_validate(existing.data)) != canonical(exercise):
                        raise RuntimeError(f"Exercițiul arhivat {eid} a fost modificat; verifică migrarea.")
                    session.delete(existing)
    finally:
        engine.dispose()
    return count


if __name__ == "__main__":
    print(f"Baza de date este pregătită. Exerciții noi: {initialize()}.")
