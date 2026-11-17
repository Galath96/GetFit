"""Export local din SQLite vechi, fără parole, tokenuri sau modificarea bazei."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def export(database):
    profiles = []
    with closing(sqlite3.connect(Path(database).resolve().as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(":memory:")) as db:
            source.backup(db)
            db.row_factory = sqlite3.Row
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"users", "profiles"} <= tables:
                raise ValueError("Baza nu are schema GetFit.")

            def rows(table, column, value):
                if table not in tables:
                    return []
                return db.execute(f"SELECT * FROM {table} WHERE {column}=?", (value,)).fetchall()

            for user in db.execute("SELECT id,email FROM users ORDER BY created_at"):
                saved = rows("profiles", "user_id", user["id"])
                if not saved:
                    continue
                state = {
                    "schema": 1,
                    "theme": "light",
                    "profile": json.loads(saved[0]["data"]),
                    "programs": [],
                    "active_program": None,
                    "nutrition": {"diet": "general", "goal": "maintain", "excluded": "", "target": None},
                    "menu": None,
                    "archivedMenus": [],
                    "legacy_progress": [],
                }
                for p in rows("training_programs", "user_id", user["id"]):
                    versions = sorted(
                        rows("program_versions", "program_id", p["id"]), key=lambda r: r["number"]
                    )
                    current = next((v for v in versions if v["number"] == p["current_version"]), None)
                    if not current:
                        continue
                    numbers = {v["id"]: v["number"] for v in versions}
                    program = {
                        "id": p["id"],
                        "name": p["name"],
                        "starts_on": p["starts_on"],
                        "profile": json.loads(p["profile"]),
                        "version": current["number"],
                        "weeks": json.loads(current["weeks"]),
                        "proposal": None,
                        "history": [
                            {"version": v["number"], "weeks": json.loads(v["weeks"]), "reason": v["reason"]}
                            for v in versions
                            if v["number"] != current["number"]
                        ],
                        "logs": [],
                        "reviews": [],
                    }
                    for log in rows("workout_logs", "program_id", p["id"]):
                        snap = json.loads(log["snapshot"])
                        program["logs"].append(
                            {
                                "id": log["id"],
                                "version": numbers[log["version_id"]],
                                "week": log["week"],
                                "weekday": log["weekday"],
                                "snapshot": snap["day"],
                                "data": json.loads(log["data"]),
                            }
                        )
                    program["reviews"] = [
                        {"week": r["week"], "data": json.loads(r["data"])}
                        for r in rows("weekly_reviews", "program_id", p["id"])
                    ]
                    state["programs"].append(program)
                pointers = rows("active_programs", "user_id", user["id"])
                if pointers and any(p["id"] == pointers[0]["program_id"] for p in state["programs"]):
                    state["active_program"] = pointers[0]["program_id"]
                # Înregistrările vechi fără detalii pe exercițiu se păstrează separat, fără a fabrica serii.
                recorded = {r["progress_id"] for r in rows("workout_logs", "user_id", user["id"])}
                state["legacy_progress"] = [
                    {"id": r["id"], "performed_on": r["performed_on"], "data": json.loads(r["data"])}
                    for r in rows("progress", "user_id", user["id"])
                    if r["id"] not in recorded
                ]
                profiles.append(
                    {"name": user["email"].split("@")[0][:40], "label": user["email"], "data": state}
                )
    return {"format": "getfit-legacy-transfer", "version": 1, "profiles": profiles}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    payload = export(args.database)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    print(f"Exportate {len(payload['profiles'])} profiluri. Fișier local necriptat: {args.output}")
    print("Importă-l în GetFit, alege un PIN nou, apoi păstrează exportul într-un loc privat.")
