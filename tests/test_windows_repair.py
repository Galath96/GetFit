"""Repararea mică schimbă doar pornirea, păstrează copii și revine la eșec."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def repair_module():
    spec = importlib.util.spec_from_file_location(
        "windows_repair_runtime", ROOT / "device/tools/windows_repair_runtime.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def installed(tmp_path):
    folder = tmp_path / "GetFit V.4" / "GetFit-aplicatie" / "GetFit-Windows"
    app = folder / "resources/app"
    app.mkdir(parents=True)
    (folder / "GetFit.exe").write_bytes(b"MZ executable sentinel")
    (app / "main.cjs").write_bytes(b"old startup\r\n")
    (app / "package.json").write_text(
        json.dumps({"name": "getfit-device", "main": "main.cjs", "version": "1.0.2", "custom": "retained"})
    )
    profile = tmp_path / "AppData/GetFit/IndexedDB"
    profile.mkdir(parents=True)
    (profile / "profile-data").write_bytes(b"encrypted profile sentinel")
    database = tmp_path / "GetFit V.4/var/getfit.db"
    database.parent.mkdir()
    database.write_bytes(b"SQLite previous application sentinel")
    return folder, profile, database


def files():
    return {name: (ROOT / "device/windows" / name).read_text() for name in ["startup.cjs", "main.cjs"]}


def test_repair_finds_app_backs_up_source_and_preserves_profiles(installed):
    folder, profile, database = installed
    repair = repair_module()
    app = folder / "resources/app"
    before = {n: (app / n).read_bytes() for n in ["main.cjs", "package.json"]}
    assert repair.discover(folder.parents[1]) == [folder]
    assert repair.discover(folder / "GetFit.exe") == [folder]
    backup = repair.patch_application(folder, files())
    assert all((backup / n).read_bytes() == raw for n, raw in before.items())
    assert (app / "main.cjs").read_text() == files()["main.cjs"]
    assert (app / "startup.cjs").read_text() == files()["startup.cjs"]
    metadata = json.loads((app / "package.json").read_text())
    assert metadata["version"] == "1.0.3" and metadata["custom"] == "retained"
    assert (profile / "profile-data").read_bytes() == b"encrypted profile sentinel"
    assert database.read_bytes() == b"SQLite previous application sentinel"
    assert (folder / "GetFit.exe").read_bytes() == b"MZ executable sentinel"
    assert repair.patch_application(folder, files()) is None


def test_repair_rolls_back_if_windows_refuses_a_replace(installed, monkeypatch):
    folder, profile, database = installed
    repair = repair_module()
    app = folder / "resources/app"
    before = {n: (app / n).read_bytes() for n in ["main.cjs", "package.json"]}
    original = Path.replace
    failed = False

    def denied_once(source, target):
        nonlocal failed
        if Path(target).name == "package.json" and not failed:
            failed = True
            raise PermissionError("WinError 5")
        return original(source, target)

    monkeypatch.setattr(Path, "replace", denied_once)
    with pytest.raises(PermissionError):
        repair.patch_application(folder, files())
    assert all((app / n).read_bytes() == raw for n, raw in before.items())
    assert not (app / "startup.cjs").exists()
    assert not list(app.glob("*.tmp"))
    assert (profile / "profile-data").read_bytes() == b"encrypted profile sentinel"


def test_repair_rejects_an_unrelated_program(tmp_path):
    repair = repair_module()
    with pytest.raises(ValueError, match="GetFit"):
        repair.patch_application(tmp_path, files())
    assert list(tmp_path.iterdir()) == []


def test_delivered_repair_runs_in_a_folder_with_spaces(installed):
    import subprocess
    import sys

    folder, profile, database = installed
    script = ROOT.parent / "repara_cache_getfit.py"
    result = subprocess.run(
        [sys.executable, str(script), "--app", str(folder)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Pornirea GetFit a fost corectată." in result.stdout
    assert (folder / "resources/app/startup.cjs").read_text() == files()["startup.cjs"]
    assert (profile / "profile-data").read_bytes() == b"encrypted profile sentinel"
    assert database.read_bytes() == b"SQLite previous application sentinel"
