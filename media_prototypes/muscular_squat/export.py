"""Exportă prototipul în MP4 și GIF reale, cu aceleași 96 de cadre originale."""

import subprocess
from pathlib import Path

OUT = Path("/workspace/artifacts/exercise-squat-muscular")
ARTIFACTS = OUT.parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def export():
    (OUT / "title.txt").write_text("Genuflexiuni", encoding="utf8")
    (OUT / "subtitle.txt").write_text("Cu greutatea corpului", encoding="utf8")
    (OUT / "footer.txt").write_text("GetFit · Model uman 3D", encoding="utf8")
    annotations = ",".join(
        [
            f"drawtext=fontfile={FONT}:textfile={OUT}/title.txt:fontcolor=0x101422:fontsize=36:x=40:y=34",
            f"drawtext=fontfile={FONT}:textfile={OUT}/subtitle.txt:fontcolor=0x555b6b:fontsize=22:x=40:y=83",
            f"drawtext=fontfile={FONT}:textfile={OUT}/footer.txt:fontcolor=0x555b6b:fontsize=17:x=40:y=h-40",
        ]
    )
    mp4 = ARTIFACTS / "GetFit-genuflexiuni-model-muscular.mp4"
    gif = ARTIFACTS / "GetFit-genuflexiuni-model-muscular.gif"
    run(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-framerate",
        "24",
        "-i",
        OUT / "frames/%04d.png",
        "-vf",
        annotations,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "5",
        "-movflags",
        "+faststart",
        "-an",
        mp4,
    )
    filters = (
        "[0:v]"
        + annotations
        + ",split[a][b];[a]palettegen=max_colors=256:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle"
    )
    run(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-framerate",
        "24",
        "-i",
        OUT / "frames/%04d.png",
        "-filter_complex",
        filters,
        "-loop",
        "0",
        gif,
    )
    run(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        OUT / "frames/0000.png",
        "-vf",
        annotations,
        "-frames:v",
        "1",
        ARTIFACTS / "GetFit-genuflexiuni-model-muscular-poster.png",
    )
    info = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames:format=duration",
            "-of",
            "json",
            str(mp4),
        ],
        text=True,
    )
    (OUT / "export-info.json").write_text(info, encoding="utf8")
    print(info)
    print("GIF", gif.stat().st_size, "octeți; MP4", mp4.stat().st_size, "octeți")


if __name__ == "__main__":
    export()
