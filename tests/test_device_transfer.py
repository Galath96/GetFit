"""Transfer local fără parole și reconstrucție exactă a APK-ului semnat."""

import importlib.util
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "device/tools" / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_legacy_export_reads_wal_without_passwords_or_source_changes(tmp_path):
    dbfile = tmp_path / "old.db"
    with sqlite3.connect(dbfile) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""CREATE TABLE users(id TEXT,email TEXT,password_hash TEXT,created_at TEXT);
        CREATE TABLE profiles(user_id TEXT,data TEXT);
        CREATE TABLE progress(id TEXT,user_id TEXT,performed_on TEXT,data TEXT);""")
        db.execute(
            "INSERT INTO users VALUES(?,?,?,?)",
            ("user", "ana@example.com", "private-password-hash", "2026-11-01"),
        )
        db.execute("INSERT INTO profiles VALUES(?,?)", ("user", json.dumps({"goal": "general"})))
        db.execute(
            "INSERT INTO progress VALUES(?,?,?,?)",
            (
                "old-log",
                "user",
                "2026-11-16",
                json.dumps({"duration_minutes": 30, "notes": "Înregistrare veche"}),
            ),
        )
        db.commit()
        before = dbfile.read_bytes()
        result = module("export_legacy").export(dbfile)
        assert dbfile.read_bytes() == before
        assert "private-password-hash" not in json.dumps(result)
        profile = result["profiles"][0]
        assert profile["name"] == "ana" and profile["label"] == "ana@example.com"
        assert profile["data"]["legacy_progress"][0]["data"]["notes"] == "Înregistrare veche"
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_apk_template_reconstructs_every_signed_byte(tmp_path):
    apk = ROOT / "dist/device/GetFit-Android.apk"
    installer = ROOT.parent / "instaleaza_getfit_aplicatie.py"
    if not apk.exists() or not installer.exists():
        pytest.skip("Pachetele native se construiesc separat.")
    spec = importlib.util.spec_from_file_location("delivered_installer", installer)
    generated = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generated)
    import base64
    import io
    import zlib

    raw = zlib.decompress(base64.b64decode(generated.PAYLOAD))
    assert generated.digest(raw) == generated.PAYLOAD_SHA256
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        config = json.loads(z.read("distribution.json"))
        target = tmp_path / "GetFit.apk"
        generated.reconstruct_apk(
            z.read("android-template.bin"), config["android"], ROOT / "dist/device/web", target
        )
    assert target.read_bytes() == apk.read_bytes()
