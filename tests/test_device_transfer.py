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


def test_original_video_samples_restore_exact_delivery_bytes(tmp_path):
    import base64

    runtime = module("installer_runtime")
    original = tmp_path / "original.mp4"
    original.write_bytes(b"source-headerFRAME1audioFRAME2source-trailer")
    expected = b"new-headerFRAME1FRAME2end"
    recipe = {
        "source_name": original.name,
        "source_sha256": runtime.digest(original.read_bytes()),
        "target": "exercises/example.mp4",
        "sha256": runtime.digest(expected),
        "chunks": [
            base64.b64encode(b"new-header").decode(),
            [13, 6],
            [24, 6],
            base64.b64encode(b"end").decode(),
        ],
    }
    sources = runtime.resolve_video_sources([recipe], tmp_path)
    runtime.restore_video(recipe, sources[original.name], tmp_path / "web")
    assert (tmp_path / "web/exercises/example.mp4").read_bytes() == expected
    assert original.read_bytes() == b"source-headerFRAME1audioFRAME2source-trailer"
    renamed = original.rename(tmp_path / "renamed.MP4")
    assert runtime.resolve_video_sources([recipe], tmp_path)["original.mp4"] == renamed


def test_original_video_selection_rejects_modified_or_missing_files(tmp_path):
    runtime = module("installer_runtime")
    (tmp_path / "movement.mp4").write_bytes(b"modified")
    recipe = {"source_name": "movement.mp4", "source_sha256": runtime.digest(b"expected")}
    with pytest.raises(ValueError, match="movement.mp4"):
        runtime.resolve_video_sources([recipe], tmp_path)
    (tmp_path / "movement.mp4").unlink()
    with pytest.raises(ValueError, match="movement.mp4"):
        runtime.resolve_video_sources([recipe], tmp_path)


def test_video_reconstruction_refuses_paths_outside_app_and_bad_checksums(tmp_path):
    runtime = module("installer_runtime")
    original = tmp_path / "movement.mp4"
    original.write_bytes(b"samples")
    recipe = {
        "source_name": original.name,
        "source_sha256": runtime.digest(b"samples"),
        "target": "../escape.mp4",
        "sha256": runtime.digest(b"wrong"),
        "chunks": [[0, 7]],
    }
    with pytest.raises(ValueError, match="Cale"):
        runtime.restore_video(recipe, original, tmp_path / "web")
    recipe["target"] = "exercises/failed.mp4"
    with pytest.raises(ValueError, match="Reconstrucția"):
        runtime.restore_video(recipe, original, tmp_path / "web")
    assert not (tmp_path / "web/exercises/failed.mp4").exists()
