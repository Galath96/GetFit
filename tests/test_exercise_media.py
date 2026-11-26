"""Media-backed selection, archived records and local playback delivery."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import select

from getfit.catalog import BY_ID, CATALOG, RETIRED, eligible
from getfit.db import ExerciseRecord, database
from getfit.domain import EQUIPMENT, UserProfile, WorkoutItem, WorkoutPlan
from getfit.exercise_media import MEDIA_IDS
from getfit.optimization.constraints import validate
from getfit.optimization.problem import OptimizationProblem, make_day
from getfit.presentation import describe
from scripts.init_db import initialize

ROOT = Path(__file__).resolve().parents[1]


def test_all_offered_exercises_have_packaged_user_media():
    manifest = json.loads((ROOT / "device/media/exercise-media.json").read_text())
    assert {e.id for e in CATALOG} == MEDIA_IDS == {e["id"] for e in manifest["items"]}
    for row in manifest["items"]:
        ex = BY_ID[row["id"]]
        clip = ROOT / "device/web" / ex.video
        assert clip.read_bytes()[4:8] == b"ftyp"
        assert hashlib.sha256(clip.read_bytes()).hexdigest() == row["sha256"]
        assert (ROOT / "device/web" / ex.image).read_bytes().startswith(b"\xff\xd8")


def test_retired_definitions_are_readable_but_never_eligible():
    profile = UserProfile(environment="gym", equipment=frozenset(EQUIPMENT), level=3)
    assert RETIRED and not set(RETIRED) & MEDIA_IDS
    assert all(not eligible(e, profile) for e in RETIRED.values())
    assert all(BY_ID[k].name for k in RETIRED)
    day = make_day(
        0,
        [
            WorkoutItem(exercise_id="chest_press_iso", sets=2, duration_seconds=20, rest_seconds=45),
            WorkoutItem(exercise_id="self_curl", sets=2, repetitions=10, rest_seconds=60),
        ],
        UserProfile(),
    )
    plan = WorkoutPlan(days=(day,))
    description = describe(plan)[0]
    assert all(i["retired"] and i["video"] is None for i in description["items"])
    assert any(v.code == "ineligible" for v in validate(plan, OptimizationProblem(UserProfile())))


def test_old_catalog_migrates_to_media_catalog_without_reseeding_duplicates(tmp_path):
    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    initialize(url)
    engine, sessions = database(url)
    with sessions.begin() as session:
        for ex in BY_ID.values():
            data = ex.model_dump(mode="json")
            data.update(image=None, video=None)
            row = session.get(ExerciseRecord, ex.id)
            if row:
                row.data = data
                row.catalog_version = "demo-1"
            else:
                session.add(ExerciseRecord(id=ex.id, name=ex.name, catalog_version="demo-1", data=data))
    assert initialize(url) == 0
    with sessions() as session:
        assert set(session.scalars(select(ExerciseRecord.id))) == MEDIA_IDS
    assert initialize(url) == 0
    engine.dispose()


def test_local_video_range_is_seekable_and_retired_exercises_are_not_listed(client):
    response = client.get("/exercises/wall_pushup.mp4", headers={"Range": "bytes=0-63"})
    assert response.status_code == 206
    assert len(response.content) == 64 and response.content[4:8] == b"ftyp"
    assert response.headers["content-type"].startswith("video/mp4")
    assert response.headers["content-range"].startswith("bytes 0-63/")
    assert client.get("/exercises/chest_press_iso.mp4").status_code == 404


def test_android_media_byte_ranges_and_stream_limits(tmp_path):
    java = shutil.which("java")
    if not java:
        pytest.skip("JDK indisponibil")
    harness = tmp_path / "MediaCheck.java"
    harness.write_text("""import ro.getfit.app.MediaRange;
import java.io.*;
public class MediaCheck {
  static void check(String range,long start,long end,int status) throws Exception {
    MediaRange r=MediaRange.parse(range,10);
    if(r.start!=start||r.end!=end||r.status!=status)throw new AssertionError(range);
  }
  public static void main(String[] args) throws Exception {
    check(null,0,9,200);check("bytes=2-4",2,4,206);
    check("bytes=5-",5,9,206);check("bytes=-3",7,9,206);
    check("bytes=0-100",0,9,206);check("bytes=20-",0,-1,416);
    check("bytes=6-2",0,-1,416);check("bytes=-0",0,-1,416);
    check("bytes=0-1,4-5",0,-1,416);check("garbage",0,-1,416);
    InputStream s=MediaRange.parse("bytes=2-4",10).stream(new ByteArrayInputStream(new byte[]{0,1,2,3,4,5,6,7,8,9}));
    byte[] b=new byte[20];if(s.read(b,0,20)!=3||b[0]!=2||b[2]!=4||s.read()!=-1)throw new AssertionError("stream");
    s.close();
  }
}""")
    subprocess.run(
        [
            java,
            "--module",
            "jdk.compiler/com.sun.tools.javac.Main",
            "-d",
            str(tmp_path),
            str(ROOT / "device/android/src/ro/getfit/app/MediaRange.java"),
            str(harness),
        ],
        check=True,
    )
    subprocess.run([java, "-cp", str(tmp_path), "MediaCheck"], check=True)
